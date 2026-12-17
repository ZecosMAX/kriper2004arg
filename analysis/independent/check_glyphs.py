"""Перепроверка кадра evidence/rsa-end.png. Нужны Python, NumPy и Pillow.

На входе единственный кадр. Расстояния считаются между вырезанными знаками.
Лишь после их группировки загружается расшифровка из rsa-end.txt для сверки.
Запуск с --atlas сохраняет в папке скрипта пронумерованные образцы, чтобы
можно было проверить ручную разметку. Скрипт не расшифровывает сообщение.
"""
from pathlib import Path
import sys
import hashlib

import numpy as np
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[1] / "evidence"
SOURCE = EVIDENCE / "rsa-end.png"
SHA256 = "b2d5355205f64eb9f57997ffe68033129e0ad1a2a6aa330b01c6d75b1b97a730"

# Размеры блоков на кадре с нулевой нумерацией строк. Исключаем сдвинутую
# по вертикали подпись «n =». Для шифротекста, n и ключа нужны только длины.
layout = [
    "RSA-1024", "Padding: OAEP", "Hash: SHA-256", "MGF: MGF1(SHA-256)",
    "Label: empty", "Plaintext encoding: UTF-8", "Ciphertext encoding: Base64",
    "e = 65537", "", *["?" * 64] * 4, "(hex)", "Ciphertext:",
    "?" * 64, "?" * 64, "?" * 44, "-----BEGIN PUBLIC KEY-----",
    *["?" * 64] * 3, "?" * 24, "-----END PUBLIC KEY-----",
]

# Разметка представителей групп по зрительному чтению увеличенных вырезок.
# Только для указанного кадра и этого порядка групп (см. --atlas).
labels = """
RSA-1024Padding:
OAEHashA-256MGF:
(SHA256)Label:em
ptyPlaintexecodi
gUTF8CpherxtncoB
as64=537a20ad541
8f3b70ac8869dc9b
1bc3f0424349ba0c
b424b20ef0f359ad
96fabded1a588443
b34d9CDCjqBamkrz
XJEMF/IOMbWOvZNV
R4QNzGjlqD+YJkw3
ubyL5xQyNSFXGkKA
q----IPULCKIGqGQ
BguDREa+dvr-----
E
""".replace("\n", "")


def image_cells():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Разметка для другого кадра")
    green = np.asarray(Image.open(SOURCE))[:, :, 1].astype(float)
    indices = np.flatnonzero(green.max(axis=1) > 125)
    tops = [x[0] for x in np.split(indices, np.flatnonzero(np.diff(indices) != 1) + 1)]
    assert len(tops) == len(layout)
    pos = [(r, j) for r, line in enumerate(layout)
           for j, char in enumerate(line) if char != " "]
    crops = []
    for r, j in pos:
        x = round(83.75 + 17.581 * j)
        crops.append(green[tops[r] - 2:tops[r] + 22, x - 8:x + 9])
    return np.clip((np.asarray(crops, dtype=np.float32) - 50) / 160, 0, 1), pos


def nearest_groups(cells):
    """Объединяем каждый знак с ближайшим другим знаком, допуская сдвиг ±1."""
    padded = np.pad(cells, ((0, 0), (1, 1), (1, 1)))
    flat = cells.reshape(len(cells), -1)
    norm = (flat ** 2).sum(axis=1)
    dist = np.full((len(cells), len(cells)), np.inf)
    for dy in range(3):
        for dx in range(3):
            shifted = padded[:, dy:dy + 24, dx:dx + 17].reshape(flat.shape)
            # Учитываем вклад пикселей сдвинутого символа за пределами ячейки.
            dist = np.minimum(dist, norm[:, None] + norm[None, :] - 2 * (flat @ shifted.T))
    np.fill_diagonal(dist, np.inf)
    groups = [{i} for i in range(len(cells))]
    for i, j in enumerate(dist.argmin(axis=1)):
        merged = groups[i] | groups[j]
        for k in merged:
            groups[k] = merged
    return list(dict.fromkeys(tuple(sorted(g)) for g in groups))


def save_atlas(groups, cells):
    atlas = Image.new("RGB", (16 * 62, 95 * ((len(groups) + 15) // 16)), "black")
    draw = ImageDraw.Draw(atlas)
    for index, group in enumerate(groups):
        y, x = divmod(index, 16)
        draw.text((x * 62 + 12, y * 95), str(index), fill="red")
        im = Image.fromarray((cells[group[0]] * 255).astype("uint8"))
        atlas.paste(im.resize((51, 72), Image.Resampling.NEAREST), (x * 62, y * 95 + 17))
    atlas.save(HERE / "atlas.png")


def main():
    cells, pos = image_cells()
    groups = nearest_groups(cells)
    if "--atlas" in sys.argv:
        save_atlas(groups, cells)
    if len(labels) != len(groups):
        raise ValueError("Изменилось число групп, проверьте атлас")
    reconstructed = [list(line) for line in layout]
    for label, group in zip(labels, groups):
        for i in group:
            r, j = pos[i]
            reconstructed[r][j] = label
    actual = ["".join(line) for line in reconstructed]
    ref = (EVIDENCE / "rsa-end.txt").read_text(encoding="utf-8").splitlines()
    expected = ref[3:11] + [""] + ref[12:16] + ["(hex)"] + ref[17:21] + ref[22:28]
    for name, start, end in [("n", 9, 13), ("Ciphertext", 15, 18), ("PEM", 19, 23)]:
        print(name, sum(map(len, actual[start:end])), "chars")
        for r in range(start, end):
            print(actual[r])
    if actual != expected:
        for i, (line, reference) in enumerate(zip(actual, expected), start=1):
            if line != reference:
                print("Check row", i, line, reference)
        raise SystemExit(1)
    print("Match with transcription. Single screenshot only.")


if __name__ == "__main__":
    main()
