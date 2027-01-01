"""
ssl_utils.py - Generates a Local Root CA and signed Server TLS/SSL Certificate for HTTPS
"""

import os
import socket
import ipaddress
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def get_local_ip():
    """Detect primary LAN IP address for SAN inclusion."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.5)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return None


def ensure_ssl_cert(certs_dir=None):
    """
    Ensure a Local Root CA (ca.pem) and signed Server Certificate (fullchain.pem, key.pem)
    exist in certs_dir with Proper KeyUsage, ExtendedKeyUsage (SERVER_AUTH), and SANs.
    """
    if certs_dir is None:
        certs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "certs")
    os.makedirs(certs_dir, exist_ok=True)

    ca_cert_path = os.path.join(certs_dir, "ca.pem")
    ca_key_path = os.path.join(certs_dir, "ca-key.pem")
    cert_path = os.path.join(certs_dir, "cert.pem")
    fullchain_path = os.path.join(certs_dir, "fullchain.pem")
    key_path = os.path.join(certs_dir, "key.pem")

    if all(os.path.exists(p) for p in (ca_cert_path, cert_path, fullchain_path, key_path)):
        local_ip = get_local_ip()
        try:
            with open(cert_path, "rb") as f:
                existing_cert = x509.load_pem_x509_certificate(f.read())
            san_ext = existing_cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            existing_ips = {str(ip) for ip in san_ext.get_values_for_type(x509.IPAddress)}
            if not local_ip or local_ip in existing_ips:
                return fullchain_path, key_path
        except Exception:
            return fullchain_path, key_path

    now = datetime.now(timezone.utc)

    # 1. Load or Generate Local Root CA
    if os.path.exists(ca_cert_path) and os.path.exists(ca_key_path):
        with open(ca_key_path, "rb") as f:
            ca_key = serialization.load_pem_private_key(f.read(), password=None)
        with open(ca_cert_path, "rb") as f:
            ca_cert = x509.load_pem_x509_certificate(f.read())
        ca_name = ca_cert.subject
        ca_ski = x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key())
    else:
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        ca_name = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "NG"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Lagos"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Esan Adewale Francis Local Root CA"),
            x509.NameAttribute(NameOID.COMMON_NAME, "Francis CV Local Root CA"),
        ])
        ca_ski = x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key())

        ca_cert = (
            x509.CertificateBuilder()
            .subject_name(ca_name)
            .issuer_name(ca_name)
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=1825))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=False,
                    content_commitment=False,
                    key_encipherment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    key_cert_sign=True,
                    crl_sign=True,
                    encipher_only=False,
                    decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(ca_ski, critical=False)
            .sign(ca_key, hashes.SHA256())
        )

    # 2. Generate Server Leaf Certificate signed by Local Root CA
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_name = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "NG"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Lagos"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Esan Adewale Francis CV Portal"),
        x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
    ])

    san_list = [
        x509.DNSName("localhost"),
        x509.DNSName("francis-cv.local"),
        x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
    ]
    custom_domain = os.environ.get("CV_DOMAIN", "").strip()
    if custom_domain and custom_domain not in ("localhost", "francis-cv.local"):
        san_list.append(x509.DNSName(custom_domain))

    local_ip = get_local_ip()
    if local_ip and local_ip != "127.0.0.1":
        try:
            san_list.append(x509.IPAddress(ipaddress.IPv4Address(local_ip)))
        except ValueError:
            pass

    server_ski = x509.SubjectKeyIdentifier.from_public_key(server_key.public_key())
    server_aki = x509.AuthorityKeyIdentifier.from_issuer_subject_key_identifier(ca_ski)

    server_cert = (
        x509.CertificateBuilder()
        .subject_name(server_name)
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(san_list), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(server_ski, critical=False)
        .add_extension(server_aki, critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    ca_cert_bytes = ca_cert.public_bytes(serialization.Encoding.PEM)
    server_cert_bytes = server_cert.public_bytes(serialization.Encoding.PEM)

    with open(ca_key_path, "wb") as f:
        f.write(
            ca_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
    with open(ca_cert_path, "wb") as f:
        f.write(ca_cert_bytes)

    with open(key_path, "wb") as f:
        f.write(
            server_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
    with open(cert_path, "wb") as f:
        f.write(server_cert_bytes)
    with open(fullchain_path, "wb") as f:
        f.write(server_cert_bytes + ca_cert_bytes)

    return fullchain_path, key_path
