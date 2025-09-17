from preprocessing import Preprocessor
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, classification_report
import joblib

# Load & preprocess dataset
preprocessor = Preprocessor("welfake.csv")
X_train_vec, X_test_vec, X_train_final, X_test_final, y_train, y_test, vectorizer = preprocessor.get_data()

# Models with class balance handling
models = {
    "Naive Bayes": MultinomialNB(),   # NB doesn’t use class_weight
    "SVM": LinearSVC(class_weight="balanced"),
    "ANN": MLPClassifier(hidden_layer_sizes=(100,),
                         max_iter=300,
                         random_state=42,
                         solver="adam")
}

best_model_name, best_acc, best_model = None, 0, None

for name, model in models.items():
    print(f"\n🔹 Training {name}...")

    # Naive Bayes: only TF-IDF (no sentiment)
    if name == "Naive Bayes":
        model.fit(X_train_vec, y_train)
        y_pred = model.predict(X_test_vec)
    else:
        model.fit(X_train_final, y_train)
        y_pred = model.predict(X_test_final)

    acc = accuracy_score(y_test, y_pred)
    print(f"{name} Accuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred))

    if acc > best_acc:
        best_model_name, best_acc, best_model = name, acc, model

print(f"\n✅ Best Model: {best_model_name} with Accuracy {best_acc:.4f}")

# Save best model and vectorizer
joblib.dump(best_model, "fake_news_model.pkl")
joblib.dump(vectorizer, "vectorizer.pkl")
print("💾 Best model and vectorizer saved!")
