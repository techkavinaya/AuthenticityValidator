def calculate_authenticity(
    plagiarism,
    ai_score,
    grammar_errors,
    readability
):

    score = 100

    score -= plagiarism * 0.5

    score -= ai_score * 0.3

    score -= grammar_errors * 0.4

    if readability < 40:
        score -= 10

    if score < 0:
        score = 0

    return round(score, 2)