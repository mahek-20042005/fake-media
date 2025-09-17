import joblib
import numpy as np
from scipy.sparse import hstack
from preprocessing import Preprocessor

# Load model and vectorizer
model = joblib.load("fake_news_model.pkl")
vectorizer = joblib.load("vectorizer.pkl")

# Reuse Preprocessor class
preprocessor = Preprocessor()

def predict_news(text):
    text_cleaned = preprocessor.clean_text(text)
    text_processed = preprocessor.nltk_preprocess(text_cleaned)

    # Reject if input is too short after preprocessing
    if not text_processed.strip() or len(text_processed.split()) < 3:
        return "⚠️ Input too short to classify reliably"

    # TF-IDF
    X_vec = vectorizer.transform([text_processed])

    # Sentiment
    sentiment = np.array([preprocessor.get_sentiment(text_processed)]).reshape(-1, 1)

    try:
        # For models trained with TF-IDF + sentiment (SVM/ANN)
        X_final = hstack([X_vec, sentiment])
        prediction = model.predict(X_final)[0]
    except ValueError:
        # For models trained with only TF-IDF (Naive Bayes)
        prediction = model.predict(X_vec)[0]

    return "✅ Real News" if prediction == 1 else "❌ Fake News"


# Example usage
if __name__ == "__main__":
    print("🔎 Fake News Detection System")
    while True:
        news = input("\nEnter news text (or type 'exit' to quit): ")
        if news.lower() == "exit":
            break
        result = predict_news(news)
        print("Result:", result)
