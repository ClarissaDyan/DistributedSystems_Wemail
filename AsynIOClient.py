import sys
import asyncio
import argparse # Import argparse

async def write_messages(writer: asyncio.StreamWriter):
    # fungsi untuk mengirim pesan dari client ke server
    print("Ketik perintah (HELP untuk bantuan, QUIT untuk keluar):")
    while True:
        # membaca input dari user menggunakan thread agar tidak blocking
        message = await asyncio.to_thread(sys.stdin.readline)
        if not message:
            continue

        # encode pesan menjadi bytes dan kirim ke server
        writer.write(message.encode())
        # tunggu sampai data benar-benar terkirim
        await writer.drain()

        # jika user ketik QUIT, keluar dari loop
        if message.strip().upper() == "QUIT":
            print("Perintah QUIT dikirim. Menutup client...")
            break

    print("Client: selesai input, keluar dari write_messages().")


async def read_messages(reader: asyncio.StreamReader):
    # fungsi untuk menerima dan menampilkan pesan dari server
    try:
        while True:
            # membaca response dari server per baris
            result_bytes = await reader.readline()
            if not result_bytes:
                # jika tidak ada data, berarti koneksi terputus
                print("Koneksi ke server terputus.")
                break
            # decode bytes menjadi string dan tampilkan
            response = result_bytes.decode()
            print(response.strip())
    except asyncio.CancelledError:
        # menangani jika task dibatalkan
        pass


async def main():
    # Setup Argument Parser
    parser = argparse.ArgumentParser(description="WeMail Client")
    parser.add_argument("-H", "--host", type=str, default="127.0.0.1", help="Alamat IP Server (Default: 127.0.0.1)")
    parser.add_argument("-p", "--port", type=int, default=50000, help="Port Server (Default: 50000)")
    args = parser.parse_args()

    server_address = args.host
    server_port = args.port

    # mencoba koneksi ke server
    print(f"Menghubungkan ke {server_address}:{server_port}...")
    try:
        reader, writer = await asyncio.open_connection(server_address, server_port)
    except ConnectionRefusedError:
        print(f"[ERROR] Tidak bisa terhubung ke {server_address}:{server_port}. Pastikan server menyala.")
        return

    print("Terhubung ke WeMail Server.\n")

    # membuat task untuk membaca pesan dari server secara async
    read_task = asyncio.create_task(read_messages(reader))
    
    # menjalankan fungsi untuk menulis pesan (blocking sampai selesai)
    try:
        await write_messages(writer)
    except KeyboardInterrupt:
        print("\nForce close detected.")
    finally:
        # membatalkan task baca pesan karena sudah selesai
        read_task.cancel()
        
        # menutup koneksi ke server
        print("Disconnecting dari server...")
        writer.close()
        await writer.wait_closed()
        print("Done.")


# entry point program
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass