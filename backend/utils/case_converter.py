def camel_case_to_snake_case(input_str: str) -> str:
    chars = []
    for c_idx, char in enumerate(input_str):
        if c_idx and char.isupper():
            nxt_idx = c_idx + 1
            flag = nxt_idx >= len(input_str) or input_str[nxt_idx].isupper()
            prev_char = input_str[c_idx - 1]
            if prev_char.isupper() and flag:
                pass
            else:
                chars.append("_")
        chars.append(char.lower())
    return "".join(chars)


def to_camel_case(text: str) -> str:
    if not text:
        return text
    if not any(c in text for c in (" ", "_", "-")) and any(c.isupper() for c in text[1:]):
        return text
    words = text.replace("_", " ").replace("-", " ").split()
    if not words:
        return text
    return words[0].lower() + "".join(w.capitalize() for w in words[1:])
