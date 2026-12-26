import base64
from functools import cache
from hashlib import sha256

FIXTURE_MODULUS = int(
    "b1b31e46570ae3031e0abfc44256733d895d857c115e0758fa8b871d1b9a5e3e864f364c"
    "b5a9f2a8faed33d5686c22c2bb7ec7e4ed207d71af0706eea6a66d8bbba2456a68bac887"
    "69bf809f555363f78fe7db1b0fb8adcd582e1caa2f03554852ec8d386b54890543e93c8c"
    "464e4456efe1d01f5fff5f5c044d84ec7d0fc25f893a373b181dc9047de144c1e1110811"
    "a5b601adcd6314f2c2b9a2c18bc56abb75a9f5ead26e46fa5a3f0c4ad16f4423d29553c8"
    "381e7b17f1399f3ce9e30cafc38d09707a9cd556c091f9ce95a74b5c556cae8f0e00e87d"
    "04365010e564d08444349718a9eb28c05120c14fa2cf43e9a489438e1b8e8331c269afe4"
    "33de473e24f7209fc6247fc33fdcf78b843c2445273f5e96ed23385f5f794942f2848da2"
    "c72bf291327555ef8e86909dab5cc0a40ec744e63f1a549a7065eb14d06cc11610d724ff"
    "2b6625dc8fc34e2fe1f818fa33f9de2634cb247aa52270a8ab8c09b8bf8878758fa06fe5"
    "06b8985463323928108bb544ed90da208286ad38fd5d1aa1", 16,
)

FIXTURE_SIGNING_EXPONENT = int(
    "4ee510b6f8244c3ff111a2ac972b5cc4e07d162bcc662beaf46a085603105971771e2a24"
    "8aaf669e61b1f8c672333887aec90e24f4a6ed2b1123948f568c23acdb64a35f281a6db7"
    "b95a9dd7a001832bc1c795ff00cee4d37ba8156ff5a98c2ead2a7b54a64a84ff4274863e"
    "5d649870e4d6241a19fbfeb192f37be5a76cdcc69fdda9f1e1b62fae7fd90936ef1f29ae"
    "f41cc7c80b9d470ab52bc838183f5130e37fcf402fa76879f4a1736ab06baf1c1c7dd211"
    "dde0a29431b47c9f85d419a81e4cd7f177d95428f2ee1d02b2f785f41e89ae9ff602e49e"
    "2a96211067bdf5e5f3b7c7620de4bd297984b9160ebc8f68bb54c51bf3c93610379fa3a5"
    "5f64168d31312c0a46d58fb8480779641d73a32c032f21d9d43df228c02d005782f1e0bd"
    "c4283495d1c4aad0d5731b3c4162f7afaba10396e47fc2925409e7db8c810bca6222e914"
    "957ea388e955c42817bd7df565f2f681921ffd6bb16726d01e3f7965147cc3c93d180a81"
    "785c731c7775f819d538ddfbca2ee2507988dbd59bdfa325", 16,
)

FIXTURE_PREFIX = b"stay-safe-rsa-v1 "


@cache
def signed_data(payload):
    digest_info = bytes.fromhex("3031300d060960864801650304020105000420") + sha256(payload).digest()
    block = b"\x00\x01" + b"\xff" * 330 + b"\x00" + digest_info
    signature = pow(int.from_bytes(block, "big"), FIXTURE_SIGNING_EXPONENT, FIXTURE_MODULUS)
    return FIXTURE_PREFIX + base64.b64encode(signature.to_bytes(384, "big")) + b"\n" + payload


def use_fixture_public_key():
    from stay_safe import chalkbadger_data

    chalkbadger_data.RSA_MODULUS = FIXTURE_MODULUS
