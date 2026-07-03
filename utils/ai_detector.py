import re

def detect_ai(text):

    sentences = re.split(r"[.!?]", text)

    sentences = [s.strip() for s in sentences if s.strip()]

    if len(sentences) == 0:
        return 0

    lengths = [len(sentence.split()) for sentence in sentences]

    average = sum(lengths) / len(lengths)

    variation = max(lengths) - min(lengths)

    score = 0

    if average > 18:
        score += 40

    if variation < 5:
        score += 35

    if text.count("therefore") > 2:
        score += 15

    if text.count("however") > 2:
        score += 10

    return min(score, 100)