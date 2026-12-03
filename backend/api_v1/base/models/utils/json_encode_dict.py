import json

from sqlalchemy import CLOB, TypeDecorator


class JSONEncodedDict(TypeDecorator):
    impl = CLOB

    def process_bind_param(self, value, dialect):
        if value is not None:
            if isinstance(value, str):
                try:
                    json.loads(value)
                    return value
                except json.JSONDecodeError:
                    return json.dumps(value, ensure_ascii=False)
            else:
                return json.dumps(value, ensure_ascii=False)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if isinstance(value, str):
                try:
                    parsed = json.loads(value)

                    if isinstance(parsed, str):
                        try:
                            return json.loads(parsed)
                        except json.JSONDecodeError:
                            return parsed
                    else:
                        return parsed
                except json.JSONDecodeError:
                    return value
            else:
                return value
        return value
