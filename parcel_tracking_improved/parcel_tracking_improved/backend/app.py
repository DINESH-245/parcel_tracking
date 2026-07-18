from ocr import extract_text_from_image
from utils import extract_name, extract_pincode, extract_phone, extract_address

# Image path
image_path = r"C:\Users\kaviy\Desktop\parcel tracking system\images\sample_parcel.jpeg"

# STEP 1: OCR - extract raw text
text = extract_text_from_image(image_path)

# STEP 2: Extract structured fields
name = extract_name(text)
pincode = extract_pincode(text)
phone = extract_phone(text)
address = extract_address(text, pincode, phone)

# STEP 3: Display output
print("\n========== OCR OUTPUT ==========\n")
print(text)

print("\n======= EXTRACTED DETAILS =======\n")
print("NAME     :", name)
print("ADDRESS  :", address)
print("PIN CODE :", pincode)
print("PHONE    :", phone)
