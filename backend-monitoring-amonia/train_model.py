import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import pickle
import matplotlib.pyplot as plt
import seaborn as sns

# ==================== LOAD DATA ====================
print("📊 Loading dataset...")
df = pd.read_csv('1000 data dummy tren.csv')

print(f"Dataset shape: {df.shape}")
print("\nFirst 5 rows:")
print(df.head())

print("\nDataset info:")
print(df.describe())

# ==================== FEATURE ENGINEERING ====================
# Hanya gunakan Ammonia dan Temperature (buang pH)
X = df[['Ammonia_MQ135', 'Temperature_NTC']].values
print(f"\nFeatures shape: {X.shape}")

# ==================== CREATE LABELS ====================
# Buat label berdasarkan kondisi amonia dan suhu
# Label: 0 = AMAN, 1 = WASPADA, 2 = BAHAYA

def create_labels(ammonia, temperature):
    """
    Fungsi untuk membuat label berdasarkan threshold
    
    Kriteria BAHAYA (label 2):
    - Amonia > 100 (raw value)
    - Atau Suhu > 32°C atau < 24°C
    
    Kriteria WASPADA (label 1):
    - Amonia 50-100
    - Atau Suhu 30-32°C atau 24-26°C
    
    Kriteria AMAN (label 0):
    - Amonia < 50
    - Dan Suhu 26-30°C
    """
    labels = []
    
    for amm, temp in zip(ammonia, temperature):
        # BAHAYA
        if amm > 100 or temp > 32 or temp < 24:
            labels.append(2)
        # WASPADA
        elif (50 <= amm <= 100) or (30 <= temp <= 32) or (24 <= temp <= 26):
            labels.append(1)
        # AMAN
        else:
            labels.append(0)
    
    return np.array(labels)

y = create_labels(df['Ammonia_MQ135'], df['Temperature_NTC'])

print("\nLabel distribution:")
unique, counts = np.unique(y, return_counts=True)
for label, count in zip(unique, counts):
    status = ['AMAN', 'WASPADA', 'BAHAYA'][label]
    percentage = (count / len(y)) * 100
    print(f"  {status} (label {label}): {count} samples ({percentage:.1f}%)")

# ==================== SPLIT DATA ====================
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\nTraining set: {X_train.shape[0]} samples")
print(f"Test set: {X_test.shape[0]} samples")

# ==================== FEATURE SCALING ====================
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ==================== TRAIN MODELS ====================
print("\n🤖 Training models...")

# Model 1: Random Forest
print("\n1. Training Random Forest...")
rf_model = RandomForestClassifier(
    n_estimators=200,
    max_depth=15,
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1
)
rf_model.fit(X_train_scaled, y_train)

# Model 2: Gradient Boosting
print("2. Training Gradient Boosting...")
gb_model = GradientBoostingClassifier(
    n_estimators=150,
    learning_rate=0.1,
    max_depth=5,
    random_state=42
)
gb_model.fit(X_train_scaled, y_train)

# ==================== EVALUATE MODELS ====================
print("\n📈 Evaluating models...")

# Random Forest
rf_pred = rf_model.predict(X_test_scaled)
rf_accuracy = accuracy_score(y_test, rf_pred)
print(f"\n✅ Random Forest Accuracy: {rf_accuracy*100:.2f}%")
print("\nClassification Report (Random Forest):")
print(classification_report(y_test, rf_pred, 
                          target_names=['AMAN', 'WASPADA', 'BAHAYA']))

# Gradient Boosting
gb_pred = gb_model.predict(X_test_scaled)
gb_accuracy = accuracy_score(y_test, gb_pred)
print(f"\n✅ Gradient Boosting Accuracy: {gb_accuracy*100:.2f}%")
print("\nClassification Report (Gradient Boosting):")
print(classification_report(y_test, gb_pred, 
                          target_names=['AMAN', 'WASPADA', 'BAHAYA']))

# Pilih model terbaik
best_model = rf_model if rf_accuracy > gb_accuracy else gb_model
best_model_name = "Random Forest" if rf_accuracy > gb_accuracy else "Gradient Boosting"
best_accuracy = max(rf_accuracy, gb_accuracy)

print(f"\n🏆 Best Model: {best_model_name} ({best_accuracy*100:.2f}%)")

# ==================== FEATURE IMPORTANCE ====================
print("\n📊 Feature Importance:")
feature_names = ['Ammonia_MQ135', 'Temperature_NTC']
if best_model_name == "Random Forest":
    importances = best_model.feature_importances_
else:
    importances = best_model.feature_importances_

for name, importance in zip(feature_names, importances):
    print(f"  {name}: {importance*100:.2f}%")

# ==================== SAVE MODEL ====================
print("\n💾 Saving model and scaler...")

# Save model
with open('ammonia_model.pkl', 'wb') as f:
    pickle.dump(best_model, f)
print("✅ Model saved as 'ammonia_model.pkl'")

# Save scaler
with open('scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f)
print("✅ Scaler saved as 'scaler.pkl'")

# Save model info
model_info = {
    'model_type': best_model_name,
    'accuracy': best_accuracy,
    'features': feature_names,
    'labels': ['AMAN', 'WASPADA', 'BAHAYA'],
    'feature_importance': dict(zip(feature_names, importances.tolist()))
}

with open('model_info.pkl', 'wb') as f:
    pickle.dump(model_info, f)
print("✅ Model info saved as 'model_info.pkl'")

# ==================== VISUALIZATIONS ====================
print("\n📊 Creating visualizations...")

# 1. Confusion Matrix
plt.figure(figsize=(8, 6))
cm = confusion_matrix(y_test, best_model.predict(X_test_scaled))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=['AMAN', 'WASPADA', 'BAHAYA'],
            yticklabels=['AMAN', 'WASPADA', 'BAHAYA'])
plt.title(f'Confusion Matrix - {best_model_name}')
plt.ylabel('Actual')
plt.xlabel('Predicted')
plt.tight_layout()
plt.savefig('confusion_matrix.png', dpi=300)
print("✅ Confusion matrix saved as 'confusion_matrix.png'")

# 2. Feature Importance
plt.figure(figsize=(10, 6))
plt.bar(feature_names, importances, color=['#8b5cf6', '#f97316'])
plt.title('Feature Importance')
plt.xlabel('Features')
plt.ylabel('Importance')
plt.tight_layout()
plt.savefig('feature_importance.png', dpi=300)
print("✅ Feature importance saved as 'feature_importance.png'")

# 3. Data Distribution by Label
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Ammonia distribution
for label in [0, 1, 2]:
    mask = y == label
    status = ['AMAN', 'WASPADA', 'BAHAYA'][label]
    axes[0].hist(df['Ammonia_MQ135'][mask], alpha=0.6, label=status, bins=30)
axes[0].set_xlabel('Ammonia Value')
axes[0].set_ylabel('Frequency')
axes[0].set_title('Ammonia Distribution by Status')
axes[0].legend()
axes[0].grid(alpha=0.3)

# Temperature distribution
for label in [0, 1, 2]:
    mask = y == label
    status = ['AMAN', 'WASPADA', 'BAHAYA'][label]
    axes[1].hist(df['Temperature_NTC'][mask], alpha=0.6, label=status, bins=30)
axes[1].set_xlabel('Temperature (°C)')
axes[1].set_ylabel('Frequency')
axes[1].set_title('Temperature Distribution by Status')
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig('data_distribution.png', dpi=300)
print("✅ Data distribution saved as 'data_distribution.png'")

# ==================== TEST PREDICTIONS ====================
print("\n🧪 Testing sample predictions...")

test_cases = [
    (30, 28, "Low ammonia, normal temp"),
    (60, 29, "Medium ammonia, normal temp"),
    (120, 33, "High ammonia, high temp"),
    (45, 26, "Low ammonia, cool temp")
]

print("\nSample Predictions:")
for amm, temp, desc in test_cases:
    sample = scaler.transform([[amm, temp]])
    prediction = best_model.predict(sample)[0]
    proba = best_model.predict_proba(sample)[0]
    status = ['AMAN', 'WASPADA', 'BAHAYA'][prediction]
    confidence = proba[prediction] * 100
    
    print(f"\n  Input: Ammonia={amm}, Temp={temp}°C ({desc})")
    print(f"  Prediction: {status} (confidence: {confidence:.1f}%)")
    print(f"  Probabilities: AMAN={proba[0]*100:.1f}%, WASPADA={proba[1]*100:.1f}%, BAHAYA={proba[2]*100:.1f}%")

print("\n✅ Training completed successfully!")
print(f"📁 Model files saved in current directory")
print(f"🎯 Final accuracy: {best_accuracy*100:.2f}%")