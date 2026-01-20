
import ast

s_with_newline = 'b"Line1\nLine2"'
print(f"Testing string: {repr(s_with_newline)}")

try:
    print("Attempting ast.literal_eval on original...")
    res = ast.literal_eval(s_with_newline)
    print("Success original.")
except Exception as e:
    print(f"Failed original: {e}")

try:
    print("Attempting ast.literal_eval with escaped newline...")
    s_escaped = s_with_newline.replace('\n', '\\n')
    print(f"Escaped string: {repr(s_escaped)}")
    res = ast.literal_eval(s_escaped)
    print(f"Success escaped: {res} (type: {type(res)})")
except Exception as e:
    print(f"Failed escaped: {e}")
