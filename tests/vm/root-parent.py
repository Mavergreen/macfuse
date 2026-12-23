# platform: macOS-only -- calls getattrlist(2) through ctypes on a mounted FUSE volume, with 10.9's own python 2.7
# spec: kext/macfuse-getattr.drydock -- 10.9's getattrlist answers ATTR_CMN_PAROBJID from va_parentid, which macFUSE's
#       getattr leaves unset on the volume root, so the call failed with EINVAL and Finder copies onto the volume failed
#       -50. Through Recaulk's wrapper the root's parent is 1, as HFS+ reports it, and a child's IDs still answer. The
#       child's parent is not compared with the root's OBJID: macFUSE gives a child's parent as FUSE's root node, 1, while
#       passthrough3's root reports its backing inode (2 on the 10.9 VM, 2026-12-23), before and after this wrap. The
#       second request is the one Finder's copy engine makes of the destination root.
# usage: python root-parent.py ROOT CHILD   (ROOT a FUSE volume's mount point, CHILD a directory directly in it)
import ctypes, ctypes.util, os, struct, sys
libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
root, child = sys.argv[1:3]
bad = []
class attrlist(ctypes.Structure):
    _fields_ = [("bitmapcount", ctypes.c_ushort), ("reserved", ctypes.c_ushort), ("commonattr", ctypes.c_uint),
                ("volattr", ctypes.c_uint), ("dirattr", ctypes.c_uint), ("fileattr", ctypes.c_uint),
                ("forkattr", ctypes.c_uint)]
ATTR_CMN_OBJID, ATTR_CMN_PAROBJID, ATTR_DIR_MOUNTSTATUS, FSOPT_REPORT_FULLSIZE = 0x20, 0x80, 0x4, 0x4
def ids(path):
    buf = ctypes.create_string_buffer(64)
    al = attrlist(5, 0, ATTR_CMN_OBJID | ATTR_CMN_PAROBJID, 0, 0, 0, 0)
    ctypes.set_errno(0)
    rc = libc.getattrlist(path, ctypes.byref(al), buf, 64, 0)
    e = ctypes.get_errno() if rc else 0
    if rc:
        print "getattrlist(%s, OBJID|PAROBJID) rc=%d errno=%d (%s)" % (path, rc, e, os.strerror(e))
        bad.append("%s: OBJID|PAROBJID errno %d" % (path, e))
        return None
    _, objno, _, parno, _ = struct.unpack("=IIIII", buf.raw[:20])
    print "%s objid=%d parobjid=%d" % (path, objno, parno)
    return objno, parno
r = ids(root)
ids(child)
if r and r[1] != 1:
    bad.append("the root's parent is %d, not 1" % r[1])
buf = ctypes.create_string_buffer(4096)
al = attrlist(5, 0, 0x020601ab, 0, ATTR_DIR_MOUNTSTATUS, 0, 0)
ctypes.set_errno(0)
rc = libc.getattrlist(root, ctypes.byref(al), buf, 4096, FSOPT_REPORT_FULLSIZE)
e = ctypes.get_errno() if rc else 0
print "getattrlist(%s, Finder's copy request) rc=%d errno=%d" % (root, rc, e)
if rc:
    bad.append("Finder's copy request on the root: errno %d" % e)
if bad:
    print >> sys.stderr, "root-parent: FAIL: " + "; ".join(bad)
    sys.exit(1)
print "root-parent: ok"
