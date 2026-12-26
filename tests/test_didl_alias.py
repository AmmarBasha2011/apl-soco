"""الاسم العربي القديم لاستثناء DIDL لازم يشتغل على نسختَي soco.

SoCo شالت `CannotCreateDIDLMetadata` من 0.11 وحوّلته لـ`DIDLMetadataError`، وبتشيله
خالص في الإصدار الجاي. الاختبارات دي بتشغّل الربط على نسخة فيها الكلاس القديم، ونسخة
شالته، ونسخة قديمة لسه فيها القديم بس.
"""

import importlib
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from soco_funcs import SOCO_FUNCS, SOCO_SUBSTITUTE  # noqa: E402

ALIAS = "سوكو_يكسيبتيونس_كانوت_إنشاء_DIDL_ميتاداتا"
CANONICAL = "سوكو_يكسيبتيونس_DIDL_ميتاداتا_خطأ"
OLD_PATH = "soco.exceptions.CannotCreateDIDLMetadata"

# النسخة اللي فيها الاسمين: soco من 0.11 لآخر إصدار فيه الكلاس القديم.
BOTH = """\
class SoCoException(Exception):
    pass


class CannotCreateDIDLMetadata(SoCoException):
    pass


class DIDLMetadataError(SoCoException):
    pass
"""

# النسخة اللي شالت الكلاس القديم.
NEW_ONLY = """\
class SoCoException(Exception):
    pass


class DIDLMetadataError(SoCoException):
    pass
"""

# نسخة أقدم من 0.11: مفيش DIDLMetadataError لسه.
OLD_ONLY = """\
class SoCoException(Exception):
    pass


class CannotCreateDIDLMetadata(SoCoException):
    pass
"""


class DidlAliasTest(unittest.TestCase):
    def setUp(self):
        self.tmpdirs = []

    def tearDown(self):
        for name in ("soco", "soco.exceptions"):
            sys.modules.pop(name, None)
        for tmpdir in self.tmpdirs:
            shutil.rmtree(tmpdir, ignore_errors=True)
            if tmpdir in sys.path:
                sys.path.remove(tmpdir)

    def load_soco(self, exceptions_source):
        """يبني حزمة soco وهمية بالمحتوى المطلوب ويستوردها."""
        tmpdir = tempfile.mkdtemp()
        self.tmpdirs.append(tmpdir)
        package = os.path.join(tmpdir, "soco")
        os.makedirs(package)
        with open(os.path.join(package, "__init__.py"), "w", encoding="utf8") as handle:
            handle.write("from . import exceptions\n")
        with open(os.path.join(package, "exceptions.py"), "w", encoding="utf8") as handle:
            handle.write(exceptions_source)
        sys.path.insert(0, tmpdir)
        sys.modules.pop("soco", None)
        sys.modules.pop("soco.exceptions", None)
        return importlib.import_module("soco")

    def resolve(self, soco, name):
        return eval(SOCO_FUNCS[name], {"soco": soco})

    def test_alias_points_at_the_new_name_when_both_exist(self):
        soco = self.load_soco(BOTH)
        self.assertIs(self.resolve(soco, ALIAS), soco.exceptions.DIDLMetadataError)

    def test_alias_still_works_when_soco_removed_the_old_class(self):
        soco = self.load_soco(NEW_ONLY)
        self.assertIs(self.resolve(soco, ALIAS), soco.exceptions.DIDLMetadataError)

    def test_alias_falls_back_to_the_old_class_on_older_soco(self):
        soco = self.load_soco(OLD_ONLY)
        self.assertIs(self.resolve(soco, ALIAS), soco.exceptions.CannotCreateDIDLMetadata)

    def test_calling_the_alias_works_on_both_versions(self):
        # الاستدعاء بيلزق الأقواس بعد الربط، فلازم الأقواس تلف التعبير كله.
        for source in (BOTH, NEW_ONLY, OLD_ONLY):
            soco = self.load_soco(source)
            text = SOCO_SUBSTITUTE(f"س = {ALIAS}('رسالة')")
            error = eval(text.split("=", 1)[1].strip(), {"soco": soco})
            self.assertIsInstance(error, soco.exceptions.SoCoException)

    def test_substitute_replaces_the_alias_with_the_protected_binding(self):
        soco = self.load_soco(NEW_ONLY)
        text = SOCO_SUBSTITUTE(f"حاول: {ALIAS}")
        self.assertNotIn(ALIAS, text)
        self.assertIn("DIDLMetadataError", text)
        self.assertIs(eval(text.split(":", 1)[1].strip(), {"soco": soco}), soco.exceptions.DIDLMetadataError)

    def test_the_canonical_name_is_untouched(self):
        soco = self.load_soco(NEW_ONLY)
        self.assertEqual(SOCO_FUNCS[CANONICAL], "soco.exceptions.DIDLMetadataError")
        self.assertIs(self.resolve(soco, CANONICAL), soco.exceptions.DIDLMetadataError)

    def test_the_alias_is_not_a_plain_path_to_the_removed_class(self):
        # مولّد المكتبة بيرجّع المسار القديم لو اتشغّل تاني، والاختبار ده هو اللي يمسكه.
        self.assertNotEqual(SOCO_FUNCS[ALIAS], OLD_PATH)
        self.assertIn("hasattr", SOCO_FUNCS[ALIAS])


if __name__ == "__main__":
    unittest.main()
