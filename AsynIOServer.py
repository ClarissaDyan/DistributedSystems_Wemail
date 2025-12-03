import asyncio
import argparse # Import argparse

# database lokal buat nyimpen data user dan email mereka
USERS = {
    "caca": {
        "password": "123",
        "inbox": [],
    },
    "ker": {
        "password": "123",
        "inbox": [],
    },
    "mark": {
        "password": "123",
        "inbox": [],
    },
}

# buat id per usernya 
MAIL_COUNTER = {
    "caca": 0,
    "ker": 0,
    "mark": 0,
}


def add_email(to_user: str, from_user: str, subject: str, body: str, forwarded_from=None):
    """Tambah email ke inbox user tujuan."""
    # cek apakah user tujuan ada dalam database
    if to_user not in USERS:
        return False, "User tujuan tidak ditemukan."

    # increment counter untuk mendapatkan ID email yang baru
    MAIL_COUNTER[to_user] += 1
    mail_id = MAIL_COUNTER[to_user]

    # membuat object email dengan semua informasinya
    email = {
        "id": mail_id,
        "from": from_user,
        "to": to_user,
        "subject": subject,
        "body": body,
        "read": False,
    }

    # memasukkan email ke inbox user tujuan
    USERS[to_user]["inbox"].append(email)
    return True, f"Email terkirim ke {to_user} dengan ID {mail_id}."


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    # mengambil alamat IP dari client yang terkoneksi
    addr = writer.get_extra_info("peername")
    print(f"[INFO] Client baru dari {addr}")
    # variabel untuk menyimpan username yang sedang login
    current_user = None

    async def send(text: str):
        """Helper: kirim satu baris ke client."""
        try:
            # encode text menjadi bytes dan kirim ke client
            writer.write((text + "\n").encode())
            # tunggu hingga data benar-benar terkirim
            await writer.drain()
        except ConnectionResetError:
            pass

    try:
        # menampilkan welcome message
        await send("======================================")
        await send("  Selamat datang di WeMail (AsyncIO)  ")
        await send("======================================")
        await send("Silakan login terlebih dahulu.")
        await send("")

        # memberikan 3 kesempatan untuk login
        for _ in range(3):
            await send("Username: ")
            # membaca input username dari client
            data_user = await reader.readline()
            if not data_user: break
            username = data_user.decode().strip()
            
            await send("Password: ")
            # membaca input password dari client
            data_pass = await reader.readline()
            if not data_pass: break
            password = data_pass.decode().strip()

            # memvalidasi username dan password
            if username in USERS and USERS[username]["password"] == password:
                current_user = username
                await send(f"Login berhasil. Selamat datang, {current_user}!")
                break
            else:
                await send("Username atau password salah. Coba lagi.\n")

        # jika setelah 3 percobaan masih gagal atau disconnect
        if current_user is None:
            await send("Gagal login 3 kali atau koneksi putus. Bye.")
            print(f"[INFO] Gagal login dari {addr}, koneksi ditutup.")
            writer.close()
            return

        await send("")
        await send("Ketik HELP untuk melihat daftar perintah.")
        await send("")

        # loop utama untuk menerima dan memproses command
        while True:
            # menampilkan prompt seperti terminal
            await send(f"WeMail[{current_user}]> ")
            # membaca command dari client
            line_bytes = await reader.readline()
            if not line_bytes:
                # client disconnect
                print(f"[INFO] {current_user}@{addr} disconnect.")
                break

            # decode bytes menjadi string
            line = line_bytes.decode().strip()
            if not line:
                continue

            # memisahkan command dan argumennya
            parts = line.split()
            # mengambil command dan ubah ke uppercase
            cmd = parts[0].upper()

            # command yang bisa di ketik
            if cmd == "HELP":
                await send("Daftar perintah WeMail:")
                await send("  HELP                         : Tampilkan bantuan")
                await send("  LIST                         : Tampilkan daftar email di inbox")
                await send("  SEND                         : Kirim email baru")
                await send("  READ <id>                    : Baca email dengan ID tertentu")
                await send("  QUIT                         : Keluar dari aplikasi")
                await send("")
                continue

            if cmd == "QUIT":
                await send("Logout dan menutup koneksi. Terima kasih sudah memakai WeMail.")
                print(f"[INFO] {current_user}@{addr} keluar dengan QUIT.")
                break

            if cmd == "LIST":
                inbox = USERS[current_user]["inbox"]
                if not inbox:
                    await send("Inbox kamu kosong.")
                    continue

                await send("ID | Status   | Dari     | Subjek")
                await send("-------------------------------------------")
                for email in inbox:
                    status = "READ" if email["read"] else "UNREAD"
                    await send(
                        f"{email['id']:2d} | {status:7s} | {email['from']:<8s} | {email['subject']}"
                    )
                await send("")
                continue

            if cmd == "READ":
                if len(parts) < 2:
                    await send("Usage: READ <id>")
                    continue
                try:
                    mail_id = int(parts[1])
                except ValueError:
                    await send("ID harus berupa angka.")
                    continue

                inbox = USERS[current_user]["inbox"]
                email = next((m for m in inbox if m["id"] == mail_id), None)
                if not email:
                    await send(f"Email dengan ID {mail_id} tidak ditemukan.")
                    continue

                email["read"] = True  

                await send("======================================")
                await send(f"ID      : {email['id']}")
                await send(f"From    : {email['from']}")
                await send(f"To      : {email['to']}")
                await send(f"Subject : {email['subject']}")
                await send(f"Status  : {'READ' if email['read'] else 'UNREAD'}")

            if cmd == "SEND":
                await send("== MODE SEND EMAIL ==")
                await send("Masukkan username tujuan: ")
                to_user_bytes = await reader.readline()
                if not to_user_bytes: break
                to_user = to_user_bytes.decode().strip()

                await send("Masukkan subject: ")
                subj_bytes = await reader.readline()
                if not subj_bytes: break
                subject = subj_bytes.decode().strip()

                await send("Masukkan isi (akhiri dengan baris berisi hanya titik '.'):")
                body_lines = []
                while True:
                    line_b = await reader.readline()
                    if not line_b: break
                    body_line = line_b.decode().rstrip("\n")
                    if body_line.strip() == ".":
                        break
                    body_lines.append(body_line)

                body = "\n".join(body_lines)
                success, msg = add_email(to_user, current_user, subject, body)
                await send(msg)
                await send("")
                continue

            await send(f"Perintah '{cmd}' tidak dikenal. Ketik HELP untuk bantuan.")

    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"[ERROR] Exception pada client {addr}: {e}")
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except:
            pass
        print(f"[INFO] Koneksi ke {addr} ditutup.")


async def main():
    # Setup Argument Parser
    parser = argparse.ArgumentParser(description="WeMail Server")
    parser.add_argument("-H", "--host", type=str, default="0.0.0.0", help="Host Bind IP (Default: 0.0.0.0)")
    parser.add_argument("-p", "--port", type=int, default=50000, help="Bind Port (Default: 50000)")
    args = parser.parse_args()

    # Menggunakan argument dari parser
    host_address = args.host
    host_port = args.port

    server = await asyncio.start_server(handle_client, host_address, host_port)

    print(f"WeMail Server Running di {host_address}:{host_port}")
    print("Menunggu klien WeMail...")

    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer stopped manually.")