from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from joblib import dump

# Example training data
X = [
    "Big sale today only - 50% off!",
    "Your invoice for last month",
    "Limited time offer on new products",
    "Meeting reminder for tomorrow",
    "Exclusive discount just for you",
    "Family gathering details this weekend",
]
y = ["promotion", "home", "promotion", "home", "promotion", "home"]

vectorizer = CountVectorizer()
X_vec = vectorizer.fit_transform(X)

model = MultinomialNB()
model.fit(X_vec, y)

dump(model, "promo_model.joblib")
dump(vectorizer, "promo_vectorizer.joblib")

print("✅ Promotions model trained and saved.")
