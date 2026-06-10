import qrcode
import os

def generate_qrcode(item_code, item_id, qrcode_folder):
    qrcode_data = f"http://localhost:5000/item/{item_id}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qrcode_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color='black', back_color='white')
    
    os.makedirs(qrcode_folder, exist_ok=True)
    
    filename = f"{item_code}.png"
    filepath = os.path.join(qrcode_folder, filename)
    img.save(filepath)
    
    return filepath

def generate_rfid_qrcode(rfid_tag, item_id, qrcode_folder):
    qrcode_data = f"rfid://{rfid_tag}/item/{item_id}"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qrcode_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color='black', back_color='white')
    
    os.makedirs(qrcode_folder, exist_ok=True)
    
    filename = f"rfid_{rfid_tag}.png"
    filepath = os.path.join(qrcode_folder, filename)
    img.save(filepath)
    
    return filepath
