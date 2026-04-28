// ===============================
// HELP CENTER + BOTPRESS SCRIPT
// ===============================

const CONFIG = {
  subscribeUrl: `${window.location.origin}/subscribe`,
  helpOverviewUrl: `${window.location.origin}/api/help/overview`,
  helpFeedbackUrl: `${window.location.origin}/api/help/feedback`,
  supportRequestUrl: `${window.location.origin}/api/support/request`,
  supportStatusUrl: `${window.location.origin}/api/support/status`,
  botpressShareableUrl:
    'https://cdn.botpress.cloud/webchat/v3.6/shareable.html?configUrl=https://files.bpcontent.cloud/2026/04/15/09/20260415094810-T1K3C296.json',
};

const HELP_CENTER_ITEMS = {
  track: {
    label: 'Track my order',
    description: 'Track orders by email and review ETA guidance.',
    kind: 'topic',
  },
  payment: {
    label: 'Update payment information',
    description: 'Get help with cards, UPI, wallets, and failed payments.',
    kind: 'topic',
  },
  refund: {
    label: 'Request a refund',
    description: 'Review refund eligibility and next-step guidance.',
    kind: 'topic',
  },
  promo: {
    label: 'Apply promo codes',
    description: 'Check how promo codes are applied and when they fail.',
    kind: 'topic',
  },
  late: {
    label: 'My food is late',
    description: 'Escalate delayed deliveries and review delivery support options.',
    kind: 'topic',
  },
  instructions: {
    label: 'Add delivery instructions',
    description: 'Learn where delivery notes can be added and updated.',
    kind: 'topic',
  },
  'support-status': {
    label: 'Check ticket status',
    description: 'Look up the latest status of a support request by ticket ID.',
    kind: 'topic',
  },
  cancel: {
    label: 'Cancel orders',
    description: 'Open the cancellation flow for eligible orders.',
    kind: 'action',
  },
  issue: {
    label: 'Report issues',
    description: 'Select an order and file an issue report.',
    kind: 'action',
  },
};

const RECENT_TOPICS_STORAGE_KEY = 'nufoods_recent_help_topics';
const HELP_SESSION_STORAGE_KEY = 'nufoods_help_session_id';
const LAST_SUPPORT_REQUEST_ID_STORAGE_KEY = 'nufoods_last_support_request_id';
const RECENT_TOPICS_LIMIT = 4;

let currentOrderAction = null;
let currentHelpTopic = null;

function getChatElements() {
  return {
    chatbot: document.getElementById('chatbot-container'),
    frame: document.getElementById('chatbot-frame'),
  };
}

function hydrateBotpressChat() {
  const { frame } = getChatElements();
  if (frame && frame.getAttribute('src') !== CONFIG.botpressShareableUrl) {
    frame.setAttribute('src', CONFIG.botpressShareableUrl);
  }
}

function getHelpSessionId() {
  let sessionId = localStorage.getItem(HELP_SESSION_STORAGE_KEY);
  if (!sessionId) {
    sessionId = `help_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem(HELP_SESSION_STORAGE_KEY, sessionId);
  }
  return sessionId;
}

function getRecentTopics() {
  try {
    return JSON.parse(localStorage.getItem(RECENT_TOPICS_STORAGE_KEY) || '[]');
  } catch {
    return [];
  }
}

function saveRecentTopic(topicKey) {
  const topic = HELP_CENTER_ITEMS[topicKey];
  if (!topic) return;

  const nextTopics = getRecentTopics().filter(item => item.key !== topicKey);
  nextTopics.unshift({
    key: topicKey,
    label: topic.label,
    description: topic.description,
    kind: topic.kind,
  });

  localStorage.setItem(
    RECENT_TOPICS_STORAGE_KEY,
    JSON.stringify(nextTopics.slice(0, RECENT_TOPICS_LIMIT))
  );
}

function renderRecentTopics() {
  const section = document.getElementById('recent-topics-section');
  const grid = document.getElementById('recent-topics-grid');
  if (!section || !grid) return;

  const recentTopics = getRecentTopics();
  if (!recentTopics.length) {
    section.style.display = 'none';
    grid.innerHTML = '';
    return;
  }

  section.style.display = 'block';
  grid.innerHTML = recentTopics
    .map(
      item => `
      <button class="recent-topic-card" type="button" data-recent-key="${item.key}" data-recent-kind="${item.kind}">
        <span class="recent-topic-label">${item.label}</span>
        <span class="recent-topic-description">${item.description}</span>
      </button>
    `
    )
    .join('');

  grid.querySelectorAll('[data-recent-key]').forEach(button => {
    button.addEventListener('click', () => {
      const key = button.getAttribute('data-recent-key');
      const kind = button.getAttribute('data-recent-kind');
      if (!key || !kind) return;

      if (kind === 'action') {
        openActionFlow(key);
      } else {
        openTopicFlow(key);
      }
    });
  });
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return response.json();
}

function setOverviewValue(id, value) {
  const element = document.getElementById(id);
  if (element) {
    element.textContent = value;
  }
}

async function loadHelpCenterOverview() {
  const overviewNode = document.getElementById('support-status-value');
  if (!overviewNode) return;

  try {
    const data = await fetchJson(CONFIG.helpOverviewUrl);
    setOverviewValue('support-status-value', data.support_status || 'Online');
    setOverviewValue(
      'support-status-note',
      `${data.open_support_requests || 0} open requests currently in queue`
    );
    setOverviewValue('support-first-response', data.first_response_sla || 'Under 5 min');
    setOverviewValue('support-resolution-time', data.resolution_sla || 'Same day');
    setOverviewValue('support-requests-today', data.requests_today ?? 0);
    setOverviewValue('support-issues-today', data.issues_today ?? 0);
    setOverviewValue('support-helpful-rate', `${data.helpful_rate ?? 0}%`);
  } catch {
    setOverviewValue('support-status-value', 'Available');
    setOverviewValue('support-status-note', 'Live metrics are temporarily unavailable.');
    setOverviewValue('support-first-response', 'Under 5 min');
    setOverviewValue('support-resolution-time', 'Same day');
  }
}

async function sendHelpFeedback(helpful) {
  if (!currentHelpTopic) return;

  try {
    await fetchJson(CONFIG.helpFeedbackUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        topic: currentHelpTopic,
        helpful,
        session_id: getHelpSessionId(),
      }),
    });
  } catch {
    // Best-effort feedback capture. UI should not block on this.
  }
}

async function submitSupportRequest(event) {
  event.preventDefault();

  const categoryInput = document.getElementById('support-category');
  const emailInput = document.getElementById('support-email');
  const orderIdInput = document.getElementById('support-order-id');
  const messageInput = document.getElementById('support-message');
  const resultBox = document.getElementById('support-request-result');
  const form = document.getElementById('support-request-form');

  if (!categoryInput || !emailInput || !messageInput || !resultBox || !form) return;

  const payload = {
    category: categoryInput.value.trim(),
    email: emailInput.value.trim(),
    order_id: orderIdInput?.value.trim() || '',
    message: messageInput.value.trim(),
  };

  if (!payload.email || !payload.message) {
    resultBox.textContent = 'Please enter your email address and a short description of the issue.';
    resultBox.className = 'support-request-result error';
    return;
  }

  resultBox.textContent = 'Submitting your support request...';
  resultBox.className = 'support-request-result pending';

  try {
    const data = await fetchJson(CONFIG.supportRequestUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    resultBox.textContent = `Request submitted. Your ticket ID is ${data.request_id}.`;
    resultBox.className = 'support-request-result success';
    localStorage.setItem(LAST_SUPPORT_REQUEST_ID_STORAGE_KEY, data.request_id);
    const requestIdInput = document.getElementById('support-status-request-id');
    if (requestIdInput) {
      requestIdInput.value = data.request_id;
    }
    form.reset();
    await loadHelpCenterOverview();
  } catch {
    resultBox.textContent = 'We could not submit your request right now. Please try again or contact support directly.';
    resultBox.className = 'support-request-result error';
  }
}

async function submitSupportStatusLookup(event) {
  event.preventDefault();

  const requestIdInput = document.getElementById('support-status-request-id');
  const resultBox = document.getElementById('support-status-result');
  const form = document.getElementById('support-status-form');

  if (!requestIdInput || !resultBox || !form) return;

  const requestId = requestIdInput.value.trim().toUpperCase();
  if (!requestId) {
    resultBox.textContent = 'Enter your ticket ID to check the latest status.';
    resultBox.className = 'support-request-result error';
    return;
  }

  resultBox.textContent = 'Checking ticket status...';
  resultBox.className = 'support-request-result pending';

  try {
    const data = await fetchJson(CONFIG.supportStatusUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ request_id: requestId }),
    });

    localStorage.setItem(LAST_SUPPORT_REQUEST_ID_STORAGE_KEY, data.request_id);
    const orderLabel = data.order_id ? ` Linked order: ${data.order_id}.` : '';
    resultBox.textContent = `Ticket ${data.request_id} is ${data.status}. Category: ${data.category}. Submitted on ${data.created_at.slice(0, 10)}.${orderLabel}`;
    resultBox.className = 'support-request-result success';
  } catch {
    resultBox.textContent = 'We could not find that ticket ID. Please check it and try again.';
    resultBox.className = 'support-request-result error';
  }
}

// ===============================
// TOGGLE CHATBOT
// ===============================
function toggleChatbot() {
  const { chatbot } = getChatElements();
  if (!chatbot) return;

  const nextDisplay = chatbot.style.display === 'flex' ? 'none' : 'flex';
  chatbot.style.display = nextDisplay;

  if (nextDisplay === 'flex') {
    hydrateBotpressChat();
  }
}

// ===============================
// OPEN CHAT
// ===============================
function openChat() {
  const { chatbot } = getChatElements();
  if (!chatbot) return;

  chatbot.style.display = 'flex';
  hydrateBotpressChat();
}

window.toggleChatbot = toggleChatbot;
window.openChat = openChat;

// ===============================
// FAQ INTERACTION
// ===============================
window.toggleFaq = function(index) {
  const items = document.querySelectorAll('.faq-item');
  items.forEach((item, itemIndex) => {
    if (itemIndex === index) {
      item.classList.toggle('open');
    } else {
      item.classList.remove('open');
    }
  });
};

window.subscribeNewsletter = function() {
  const emailInput = document.getElementById('newsletter-email');
  const messageBox = document.getElementById('newsletter-message');

  if (!emailInput || !messageBox) return;

  const email = emailInput.value.trim();
  const validEmail = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

  if (!email || !validEmail.test(email)) {
    messageBox.textContent = 'Please enter a valid email address to join our newsletter.';
    messageBox.style.color = '#be123c';
    return;
  }

  fetch(CONFIG.subscribeUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email }),
  })
    .then(res => {
      if (!res.ok) throw new Error('Subscription failed');
      return res.json();
    })
    .then(data => {
      emailInput.value = '';
      messageBox.textContent = data.message || 'Thanks. You are subscribed to Nufoods updates.';
      messageBox.style.color = '#16a34a';
    })
    .catch(() => {
      messageBox.textContent = 'Unable to save your email right now. Please try again later.';
      messageBox.style.color = '#be123c';
    });
};

window.filterHelpTopics = function() {
  const query = document.getElementById('help-search-input')?.value.toLowerCase() || '';
  const topics = document.querySelectorAll('.topic-card');
  const noResults = document.getElementById('no-results-message');
  let visibleAny = false;

  topics.forEach(topic => {
    const text = topic.innerText.toLowerCase();
    const show = text.includes(query);
    topic.style.display = show ? 'block' : 'none';
    if (show) visibleAny = true;
  });

  if (noResults) {
    noResults.style.display = visibleAny ? 'none' : 'block';
  }
};

window.openTopicFlow = function(topic) {
  const title = document.getElementById('topic-modal-title');
  const text = document.getElementById('topic-modal-text');
  const detail = document.getElementById('topic-modal-detail');
  const form = document.getElementById('topic-modal-form');
  const overlay = document.getElementById('topic-modal-overlay');
  const actions = document.querySelector('.topic-modal-actions');

  if (!title || !text || !detail || !form || !overlay || !actions) return;

  currentHelpTopic = topic;
  saveRecentTopic(topic);
  renderRecentTopics();

  overlay.style.display = 'flex';
  form.style.display = 'none';
  resetModalForm();

  if (topic === 'track') {
    title.textContent = 'How can I track my order?';
    text.textContent = 'We provide ETA tracking links by SMS so customers can follow their delivery in real time.';
    detail.textContent = 'ETA windows can shift because of traffic, weather, or restaurant preparation time.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="openActionFlow('track'); closeTopicModal();">Track My Orders</button>
      <button class="topic-modal-btn secondary" onclick="confirmTopicAction()">Got it</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  } else if (topic === 'payment') {
    title.textContent = 'Update payment information';
    text.textContent = 'Go to your account settings and choose the payment section to update your card, UPI, or wallet details.';
    detail.textContent = 'If your payment fails, try another method or contact support for help with saved payment options.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="confirmTopicAction()">Understood</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  } else if (topic === 'refund') {
    title.textContent = 'Request a refund';
    text.textContent = 'Refunds are reviewed after an order check. Enter your email to locate the order and report the issue quickly.';
    detail.textContent = 'Approved refunds are usually processed within 2-3 business days.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="openActionFlow('issue'); closeTopicModal();">Report an Order Issue</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  } else if (topic === 'promo') {
    title.textContent = 'Apply promo codes';
    text.textContent = 'Enter your promo code during checkout or copy it from the offers section to unlock savings.';
    detail.textContent = 'Promo codes may have expiry dates or minimum order values.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="confirmTopicAction()">Understood</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  } else if (topic === 'late') {
    title.textContent = 'My food is late';
    text.textContent = 'If your delivery is delayed, open the chat or contact support so we can help you faster.';
    detail.textContent = 'Depending on the order and delay reason, compensation may be available.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="closeTopicModal(); openChat();">Open Live Chat</button>
      <button class="topic-modal-btn secondary" onclick="openActionFlow('track'); closeTopicModal();">Track My Orders</button>
    `;
  } else if (topic === 'instructions') {
    title.textContent = 'Add delivery instructions';
    text.textContent = 'Leave gate codes, drop-off details, or special delivery notes before checkout is completed.';
    detail.textContent = 'Clear instructions help drivers deliver exactly where you want.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="confirmTopicAction()">Understood</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  } else if (topic === 'support-status') {
    title.textContent = 'Check support ticket status';
    text.textContent = 'Every submitted support request gets a ticket ID like HC-1234ABCD that you can check at any time.';
    detail.textContent = 'Use the ticket lookup panel below the support request form, or ask the chatbot with your ticket ID.';
    actions.innerHTML = `
      <button class="topic-modal-btn primary" onclick="document.getElementById('support-status-section')?.scrollIntoView({ behavior: 'smooth' }); closeTopicModal();">Open Ticket Lookup</button>
      <button class="topic-modal-btn secondary" onclick="confirmTopicAction()">Got it</button>
      <button class="topic-modal-btn secondary" onclick="needMoreHelp()">Need More Help</button>
    `;
  }
};

window.openActionFlow = function(action) {
  const title = document.getElementById('topic-modal-title');
  const text = document.getElementById('topic-modal-text');
  const detail = document.getElementById('topic-modal-detail');
  const form = document.getElementById('topic-modal-form');
  const note = document.getElementById('topic-modal-note');
  const overlay = document.getElementById('topic-modal-overlay');
  const submit = document.querySelector('.topic-modal-submit');

  if (!title || !text || !detail || !form || !note || !overlay || !submit) return;

  currentHelpTopic = action;
  saveRecentTopic(action);
  renderRecentTopics();

  overlay.style.display = 'flex';
  form.style.display = 'block';
  resetModalForm();

  currentOrderAction = action;

  if (action === 'track') {
    title.textContent = 'Track your orders';
    text.textContent = 'Enter your email address to view all your orders and their current status.';
    detail.textContent = 'We will show every order associated with this email from our database.';
    submit.textContent = 'View Orders';
  } else if (action === 'cancel') {
    title.textContent = 'Cancel your order';
    text.textContent = 'Enter your email address to view and cancel eligible orders.';
    detail.textContent = 'Select the order you want to cancel from your order history.';
    submit.textContent = 'View Orders';
  } else if (action === 'issue') {
    title.textContent = 'Report an issue';
    text.textContent = 'Enter your email address to view your orders and report issues.';
    detail.textContent = 'Select the order with the issue and provide details for our support team.';
    submit.textContent = 'View Orders';
  }

  note.textContent = 'Enter the email address used to place your orders.';
};

window.selectModalMethod = function(method) {
  const emailBtn = document.getElementById('topic-modal-email');
  const smsBtn = document.getElementById('topic-modal-sms');
  const label = document.getElementById('topic-modal-input-label');
  const input = document.getElementById('topic-modal-input');

  if (!label || !input) return;

  if (method === 'email') {
    emailBtn?.classList.add('active');
    smsBtn?.classList.remove('active');
    label.textContent = 'Email';
    input.placeholder = 'email@domain.com';
    input.type = 'email';
  } else {
    emailBtn?.classList.remove('active');
    smsBtn?.classList.add('active');
    label.textContent = 'SMS';
    input.placeholder = '+91 98765 43210';
    input.type = 'text';
  }
};

window.resetModalForm = function() {
  const emailBtn = document.getElementById('topic-modal-email');
  const smsBtn = document.getElementById('topic-modal-sms');
  const input = document.getElementById('topic-modal-input');
  const note = document.getElementById('topic-modal-note');
  const submit = document.querySelector('.topic-modal-submit');

  if (emailBtn) emailBtn.classList.add('active');
  if (smsBtn) smsBtn.classList.remove('active');

  if (input) {
    input.value = '';
    input.placeholder = 'your.email@example.com';
    input.type = 'email';
  }

  if (note) {
    note.textContent = 'Enter the email address used to place your orders.';
    note.classList.remove('success');
  }

  if (submit) {
    submit.textContent = 'View Orders';
  }
};

window.submitModalForm = function() {
  const input = document.getElementById('topic-modal-input');
  const note = document.getElementById('topic-modal-note');

  if (!input || !note) return;

  const email = input.value.trim();

  if (!email) {
    input.focus();
    note.textContent = 'Please enter your email address to continue.';
    note.classList.remove('success');
    return;
  }

  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(email)) {
    input.focus();
    note.textContent = 'Please enter a valid email address.';
    note.classList.remove('success');
    return;
  }

  if (!currentOrderAction) {
    note.textContent = 'Unable to process the request. Please select a valid action.';
    note.classList.remove('success');
    return;
  }

  let pageUrl = '';
  if (currentOrderAction === 'track') {
    pageUrl = `/track-orders?email=${encodeURIComponent(email)}`;
  } else if (currentOrderAction === 'cancel') {
    pageUrl = `/cancel-orders?email=${encodeURIComponent(email)}`;
  } else if (currentOrderAction === 'issue') {
    pageUrl = `/report-orders?email=${encodeURIComponent(email)}`;
  }

  window.location.href = pageUrl;
};

window.closeTopicModal = function() {
  const overlay = document.getElementById('topic-modal-overlay');
  if (overlay) {
    overlay.style.display = 'none';
  }
};

window.confirmTopicAction = async function() {
  await sendHelpFeedback(true);
  closeTopicModal();
  loadHelpCenterOverview();
};

window.needMoreHelp = async function() {
  await sendHelpFeedback(false);
  closeTopicModal();
  openChat();
  loadHelpCenterOverview();
};

function openRequestedHelpFlow() {
  const overlay = document.getElementById('topic-modal-overlay');
  if (!overlay) return;

  const params = new URLSearchParams(window.location.search);
  const flow = params.get('flow');
  const topic = params.get('topic');

  if (flow) {
    openActionFlow(flow);
    params.delete('flow');
  } else if (topic) {
    openTopicFlow(topic);
    params.delete('topic');
  } else {
    return;
  }

  const query = params.toString();
  const nextUrl = query ? `${window.location.pathname}?${query}` : window.location.pathname;
  window.history.replaceState({}, '', nextUrl);
}

// ===============================
// PAGE READY
// ===============================
document.addEventListener('DOMContentLoaded', function() {
  hydrateBotpressChat();
  loadHelpCenterOverview();
  renderRecentTopics();

  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      const { chatbot } = getChatElements();
      if (chatbot && chatbot.style.display === 'flex') {
        toggleChatbot();
      }
    }
  });

  const supportRequestForm = document.getElementById('support-request-form');
  if (supportRequestForm) {
    supportRequestForm.addEventListener('submit', submitSupportRequest);
  }

  const supportStatusForm = document.getElementById('support-status-form');
  if (supportStatusForm) {
    supportStatusForm.addEventListener('submit', submitSupportStatusLookup);
    const requestIdInput = document.getElementById('support-status-request-id');
    const lastRequestId = localStorage.getItem(LAST_SUPPORT_REQUEST_ID_STORAGE_KEY);
    if (requestIdInput && lastRequestId) {
      requestIdInput.value = lastRequestId;
    }
  }

  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
      e.preventDefault();
      const target = document.querySelector(this.getAttribute('href'));
      if (target) {
        target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });

  document.querySelectorAll('.topic-card.clickable').forEach(card => {
    card.addEventListener('click', () => {
      const topic = card.getAttribute('data-topic');
      if (topic) openTopicFlow(topic);
    });
  });

  document.querySelectorAll('.help-action-card.clickable').forEach(card => {
    card.addEventListener('click', () => {
      const action = card.getAttribute('data-action');
      if (action) openActionFlow(action);
    });
  });

  openRequestedHelpFlow();
});
