import serial
import time


class FingerprintModule:
    def __init__(self, port="COM16", baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.arduino = None

    def connect(self):
        try:
            if self.arduino and self.arduino.is_open:
                return True
        except Exception:
            pass

        try:
            self.arduino = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)
            print("[FINGERPRINT] Arduino connected")
            return True
        except Exception as e:
            print("[FINGERPRINT] Connection error:", e)
            return False

    def is_connected(self):
        """Return True only if Arduino/fingerprint serial connection is available."""
        return self.connect()

    def read_fingerprint_id(self):
        if not self.connect():
            return None

        try:
            data = self.arduino.readline().decode(errors="ignore").strip()

            if data:
                print("[FINGERPRINT]", data)

                if data.startswith("ID:"):
                    return int(data.split(":")[1])

        except Exception as e:
            print("[FINGERPRINT] Read error:", e)

        return None

    def enroll_fingerprint(self, fingerprint_id, callback=None, timeout=60):
        if not self.connect():
            return False

        try:
            self.arduino.write(f"ENROLL:{fingerprint_id}\n".encode())
            start_time = time.time()

            while time.time() - start_time < timeout:
                data = self.arduino.readline().decode(errors="ignore").strip()

                if data:
                    print("[FINGERPRINT]", data)

                    if callback:
                        callback(data)

                    if data == "ENROLL_SUCCESS":
                        return True

                    if data == "ENROLL_FAILED":
                        return False

            print("[FINGERPRINT] Enroll timeout")
            return False

        except Exception as e:
            print("[FINGERPRINT] Enroll error:", e)
            return False

    def delete_fingerprint(self, fingerprint_id, timeout=10):
        """
        Delete a fingerprint template from the sensor memory.

        Arduino must support command:
            DELETE:<id>

        Expected Arduino responses:
            DELETE_SUCCESS
            DELETE_FAILED
            NOT_FOUND
        """
        if fingerprint_id is None:
            return True

        if not self.connect():
            print("[FINGERPRINT] Delete blocked: sensor not connected")
            return False

        try:
            self.arduino.reset_input_buffer()
        except Exception:
            pass

        try:
            self.arduino.write(f"DELETE:{int(fingerprint_id)}\n".encode())
            start_time = time.time()

            while time.time() - start_time < timeout:
                data = self.arduino.readline().decode(errors="ignore").strip()

                if not data:
                    continue

                print("[FINGERPRINT]", data)

                if data == "DELETE_SUCCESS":
                    return True

                if data in ("DELETE_FAILED", "NOT_FOUND"):
                    return False

            print("[FINGERPRINT] Delete timeout")
            return False

        except Exception as e:
            print("[FINGERPRINT] Delete error:", e)
            return False

    def close(self):
        try:
            if self.arduino and self.arduino.is_open:
                self.arduino.close()
        except Exception:
            pass


fingerprint_module = FingerprintModule()
