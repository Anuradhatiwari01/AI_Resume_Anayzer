import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# At least 10 digits, so that year ranges are not read as phone numbers.
PHONE = re.compile(r"(?<!\d)\+?\d(?:[ \-().]{0,2}\d){9,13}(?!\d)")
