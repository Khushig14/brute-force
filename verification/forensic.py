LEET_UNDO = {"4": "a", "3": "e", "1": "i", "0": "o", "5": "s"}


def composition(password):
    classes = []
    if any(c.islower() for c in password):
        classes.append("lowercase")
    if any(c.isupper() for c in password):
        classes.append("uppercase")
    if any(c.isdigit() for c in password):
        classes.append("digit")
    if any(not c.isalnum() for c in password):
        classes.append("symbol")
    return classes


def unleet(password):
    return "".join(LEET_UNDO.get(c, c) for c in password.lower())


def is_dictionary_word(password, wordlist_set):
    return password.lower() in wordlist_set


def has_predictable_substitution(password, wordlist_set):
    plain = unleet(password)
    return plain != password.lower() and plain in wordlist_set


def analyse(username, password, wordlist_set):
    return {
        "username": username,
        "password": password,
        "length": len(password),
        "composition": composition(password),
        "reused_own_username": password.lower() == username.lower(),
        "is_common_dictionary_word": is_dictionary_word(password, wordlist_set),
        "predictable_substitution": has_predictable_substitution(password, wordlist_set),
    }
