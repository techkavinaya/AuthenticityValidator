from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def check_plagiarism(uploaded_text, database_texts):

    if len(database_texts) == 0:
        return 0, None

    documents = [uploaded_text] + database_texts

    vectorizer = TfidfVectorizer()

    vectors = vectorizer.fit_transform(documents)

    similarities = cosine_similarity(vectors)

    scores = similarities[0][1:]

    highest = max(scores)

    index = scores.argmax()

    return round(highest * 100, 2), index