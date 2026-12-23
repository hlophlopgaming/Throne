from cryptography.hazmat.primitives import padding, serialization
from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def load_rsa_public_key(pem):
    return serialization.load_pem_public_key(pem.encode('ascii'))


def rsa_pkcs1_encrypt(data, key):
    return key.encrypt(data, PKCS1v15())


def aes256_cbc_encrypt(data, key, iv):
    pad = padding.PKCS7(128).padder()
    enc = Cipher(algorithms.AES(key), modes.CBC(iv[:16])).encryptor()
    return enc.update(pad.update(data) + pad.finalize()) + enc.finalize()


def aes256_cbc_decrypt(data, key, iv):
    dec = Cipher(algorithms.AES(key), modes.CBC(iv[:16])).decryptor()
    pad = padding.PKCS7(128).unpadder()
    return pad.update(dec.update(data) + dec.finalize()) + pad.finalize()
