from spellchecker import SpellChecker
import textstat

spell = SpellChecker()

def grammar_check(text):
    words = text.split()

    errors = len(spell.unknown(words))

    readability = textstat.flesch_reading_ease(text)

    return errors, readability