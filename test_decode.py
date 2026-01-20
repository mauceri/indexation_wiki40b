
import codecs

s = r"\xc3\x89" # This simulates what we get after json.loads if the file has \\xc3\\x89
print(f"Original string: {s}")
print(f"Length: {len(s)}")

try:
    # Attempt 1: unicode_escape -> latin1 -> utf-8
    step1 = codecs.decode(s, 'unicode_escape')
    print(f"After unicode_escape: {step1} (repr: {repr(step1)})")
    
    step2 = step1.encode('latin1')
    print(f"After encode latin1: {step2}")
    
    step3 = step2.decode('utf-8')
    print(f"Result: {step3}")
except Exception as e:
    print(f"Error: {e}")
