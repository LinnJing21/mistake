import serial
import time

def read_rfid(port='COM3', baud_rate=9600, timeout=5):
    try:
        ser = serial.Serial(port, baud_rate, timeout=timeout)
        time.sleep(2)
        
        while True:
            if ser.in_waiting > 0:
                data = ser.readline().decode('utf-8').strip()
                ser.close()
                return data
        
        ser.close()
        return None
    except Exception as e:
        print(f"RFID读取错误: {e}")
        return None

def list_serial_ports():
    ports = []
    for i in range(256):
        try:
            ser = serial.Serial(f'COM{i}', 9600, timeout=1)
            ports.append(f'COM{i}')
            ser.close()
        except:
            pass
    return ports

def connect_rfid_reader(port='COM3', baud_rate=9600):
    try:
        ser = serial.Serial(port, baud_rate, timeout=5)
        return ser
    except Exception as e:
        print(f"连接RFID阅读器失败: {e}")
        return None

def read_from_serial(ser):
    try:
        if ser.in_waiting > 0:
            data = ser.readline().decode('utf-8').strip()
            return data
        return None
    except Exception as e:
        print(f"读取数据失败: {e}")
        return None
