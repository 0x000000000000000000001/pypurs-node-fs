# pypurs: raw
import os

f_OK = os.F_OK
r_OK = os.R_OK
w_OK = os.W_OK
x_OK = os.X_OK

copyFile_EXCL = 1
copyFile_FICLONE = 2
copyFile_FICLONE_FORCE = 4


def appendCopyMode(left, right):
    return left | right
