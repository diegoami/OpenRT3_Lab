"""lab_exe.py <RT3.exe 1.05> <out>: the same program with the size of its image as the fork expects it (0x9c8260); nothing else"""
import struct,sys,os
b=bytearray(open(sys.argv[1],'rb').read()); pe=struct.unpack_from('<I',b,0x3c)[0]; struct.pack_into('<I',b,pe+24+56,0x9c8260)
if os.path.exists(sys.argv[2]): os.remove(sys.argv[2])          # (a hard link: the original must not be written through it)
open(sys.argv[2],'wb').write(b)
