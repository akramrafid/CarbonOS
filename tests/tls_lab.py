"""Certificates for tests, made up on the spot, and a line between two programs that can listen, change and cut. Nothing here is a real secret."""
import datetime as dt
import ipaddress
import socket
import threading
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

DAY = dt.timedelta(days=1)


class Authority:
    def __init__(self, folder: Path, name="CarbonOS test authority"):
        self.folder, self.key, self.now = folder, ec.generate_private_key(ec.SECP256R1()), dt.datetime.now(dt.timezone.utc)
        self.name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
        self.cert = self._build(self.name, self.key.public_key(), -DAY, 30 * DAY, authority=True)
        self.file = self._write(f"ca-{id(self)}.pem", self.cert)

    def _build(self, subject, public, begin, end, names=(), authority=False):
        b = (x509.CertificateBuilder().subject_name(subject).issuer_name(self.name).public_key(public).serial_number(x509.random_serial_number())
             .not_valid_before(self.now + begin).not_valid_after(self.now + end).add_extension(x509.BasicConstraints(ca=authority, path_length=0 if authority else None), critical=True)
             .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(self.key.public_key()), critical=False)
             .add_extension(x509.SubjectKeyIdentifier.from_public_key(public), critical=False)
             .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=authority, crl_sign=authority, content_commitment=False, key_encipherment=False, data_encipherment=False,
                                          key_agreement=False, encipher_only=False, decipher_only=False), critical=True))
        if names:
            b = b.add_extension(x509.SubjectAlternativeName(names), critical=False)
        return b.sign(self.key, hashes.SHA256())

    def _write(self, name, *things):
        path = self.folder / name
        path.write_bytes(b"".join(t if isinstance(t, bytes) else t.public_bytes(serialization.Encoding.PEM) for t in things))
        return str(path)

    def server(self, begin=-DAY, end=DAY, names=None):
        """(certificate file, key file, certificate) for this computer."""
        key = ec.generate_private_key(ec.SECP256R1())
        names = names or [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
        cert = self._build(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test server")]), key.public_key(), begin, end, names)
        secret = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        return self._write(f"{cert.serial_number}.pem", cert), self._write(f"{cert.serial_number}.key", secret), cert

    def revoked(self, *certs):
        """File with the list of revoked certificates."""
        b = x509.CertificateRevocationListBuilder().issuer_name(self.name).last_update(self.now - DAY).next_update(self.now + DAY)
        for c in certs:
            b = b.add_revoked_certificate(x509.RevokedCertificateBuilder().serial_number(c.serial_number).revocation_date(self.now - DAY / 2).build())
        return self._write(f"crl-{len(certs)}.pem", b.sign(self.key, hashes.SHA256()))


class Line:
    """Sits between client and server. Keeps what it hears; `up(bytes, how many before)` may change what goes to the server, None cuts;
    `drop_answer` lets the request through, keeps the answer to itself and hangs up half a second later."""

    def __init__(self, port, up=None, drop_answer=False):
        self.target, self.up, self.drop_answer, self.heard = port, up, drop_answer, []
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self.listener.close()

    def _accept(self):
        while True:
            try:
                client, _ = self.listener.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(client,), daemon=True).start()

    def _serve(self, client):
        server, said, lock, parts = socket.create_connection(("127.0.0.1", self.target)), bytearray(), threading.Lock(), []
        self.heard.append(said)

        def cut():
            with lock:
                for s in (client, server):
                    try:
                        s.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

        def upwards():
            try:
                while data := client.recv(65536):
                    before = len(said)
                    said.extend(data)
                    parts.append(len(data))
                    if self.up:
                        data = self.up(data, before)
                        if data is None:
                            break
                    server.sendall(data)
            except OSError:
                pass
            cut()
        threading.Thread(target=upwards, daemon=True).start()
        try:
            while data := server.recv(65536):
                if self.drop_answer and len(parts) > 1:  # the client has answered the handshake: what comes now is the answer to its request
                    if self.drop_answer is True:
                        self.drop_answer = threading.Timer(0.5, cut)
                        self.drop_answer.start()
                    continue
                client.sendall(data)
        except OSError:
            pass
        cut()
