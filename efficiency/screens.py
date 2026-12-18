import base64
import hashlib
import struct
import zlib
from campaign import infer, run, stacks


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag+data))


def frame(i, crop):
    n = 256 if crop else 640
    grey = b'\xe0\xe0\xe0'
    color = b'\xff\x00\x00' if i % 2 else b'\x00\xff\x00'
    plain = b'\0' + grey*n
    edge = grey*((n-128)//2)
    block = b'\0' + edge + color*128 + edge
    pad = plain*((n-128)//2)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', n,n,8,2,0,0,0))
            + chunk(b'IDAT', zlib.compress(pad+block*128+pad)) + chunk(b'IEND', b''))


def screens(i,s):
    images = [frame(0, '08' in s), frame(i, '08' in s)]
    if '16' in s and len({hashlib.sha256(x).digest() for x in images}) == 1:
        images.pop()
    content = [dict(type='image_url', image_url=dict(url='data:image/png;base64,' + base64.b64encode(x).decode())) for x in images]
    content.append(dict(type='text', text='Last picture only: is the center red or green? Reply one word.'))
    answer,m = infer(content,i,8)
    return m, answer.lower().strip('.') == ('red' if i%2 else 'green')


if __name__ == '__main__':
    run(screens, stacks(['08','16']), 'q4', 4)
