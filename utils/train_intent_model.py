import os
import pandas as pd
import torch
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset

from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments
)

# --------------------------------
# LOAD DATA (FIXED PATH ISSUE)
# --------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "final_smart_chatbot_dataset.csv")

if not os.path.exists(DATA_PATH):
    raise FileNotFoundError("Dataset file has been removed. Training is disabled until data is restored.")

df = pd.read_csv(DATA_PATH)

texts = df["user_input"].tolist()
labels = df["intent"].tolist()

# --------------------------------
# ENCODE LABELS
# --------------------------------
label_encoder = LabelEncoder()
labels = label_encoder.fit_transform(labels)

num_labels = len(set(labels))

# --------------------------------
# TRAIN-TEST SPLIT
# --------------------------------
train_texts, val_texts, train_labels, val_labels = train_test_split(
    texts, labels, test_size=0.2, random_state=42
)

# --------------------------------
# TOKENIZATION
# --------------------------------
tokenizer = DistilBertTokenizerFast.from_pretrained("distilbert-base-uncased")

train_encodings = tokenizer(train_texts, truncation=True, padding=True)
val_encodings = tokenizer(val_texts, truncation=True, padding=True)

# --------------------------------
# DATASET CLASS
# --------------------------------
class IntentDataset(Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

train_dataset = IntentDataset(train_encodings, train_labels)
val_dataset = IntentDataset(val_encodings, val_labels)

# --------------------------------
# MODEL
# --------------------------------
model = DistilBertForSequenceClassification.from_pretrained(
    "distilbert-base-uncased",
    num_labels=num_labels
)

# --------------------------------
# TRAINING ARGUMENTS (FIXED ERROR)
# --------------------------------
training_args = TrainingArguments(
    output_dir="./intent_model",
    num_train_epochs=5,
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    logging_dir="./logs"
)

# --------------------------------
# TRAINER
# --------------------------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset
)

# --------------------------------
# TRAIN MODEL
# --------------------------------
trainer.train()

# --------------------------------
# SAVE MODEL
# --------------------------------
model.save_pretrained("intent_model")
tokenizer.save_pretrained("intent_model")

print("✅ Training completed successfully!")