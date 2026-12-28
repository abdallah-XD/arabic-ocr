"""The words the training lines are made of. All of them were typed for this project."""
import random

from .text import LETTERS

NOUNS = """
كتاب قلم مدرسة جامعة طالب أستاذ درس محاضرة امتحان نتيجة شهادة مكتبة معمل حاسوب شاشة لوحة مفتاح شبكة برنامج تطبيق موقع صفحة صورة ملف بيانات نموذج خوارزمية تجربة بحث مشروع تقرير جدول رسم
بيت باب نافذة غرفة مطبخ حديقة شارع مدينة قرية بلد وطن حدود طريق جسر محطة قطار سيارة طائرة سفينة ميناء مطار رحلة سفر حقيبة خريطة
ماء خبز لبن عسل سكر ملح شاي قهوة تفاح برتقال عنب موز تمر زيت أرز سمك دجاج بيض خضار فاكهة مائدة طبق ملعقة سكين
شمس قمر نجم سماء أرض بحر نهر جبل صحراء غابة شجرة زهرة وردة ورقة مطر ثلج ريح سحاب ضوء ظل نار دخان هواء
أب أم أخ أخت ابن بنت جد جدة عائلة صديق جار طفل رجل امرأة شاب شيخ ضيف
رأس وجه عين أذن أنف فم يد ذراع قدم قلب عقل دم عظم جلد صوت لغة كلمة حرف جملة قصة شعر رواية
سوق متجر سعر ثمن نقود بنك حساب شركة مصنع عامل مدير موظف عقد فاتورة ضريبة بضاعة مخزن صناعة زراعة تجارة اقتصاد
قانون محكمة قاض حق واجب عدل نظام دولة حكومة وزارة مجلس انتخاب رئيس وزير مؤتمر اتفاق سلام
طبيب ممرض مستشفى دواء علاج صحة مرض ألم جراحة فحص نوم راحة رياضة كرة ملعب فريق مباراة هدف فوز بطولة
وقت ساعة دقيقة ثانية يوم ليلة أسبوع شهر سنة عام قرن صباح ظهر مساء فجر ربيع صيف خريف شتاء تاريخ ماض حاضر مستقبل
علم فكرة رأي سؤال جواب مسألة حل خطأ معنى سبب نتاج هدوء خوف أمل حلم فرح حزن غضب صبر شجاعة كرم صدق أمانة ثقة احترام
ذهب فضة حديد نحاس خشب زجاج ورق قماش حجر رمل طين نفط غاز كهرباء طاقة حرارة ضغط سرعة مسافة وزن حجم مساحة زاوية دائرة مثلث خط نقطة رقم عدد
لون أبيض أسود أحمر أخضر أزرق أصفر رمادي بني
مصر القاهرة الإسكندرية الجيزة طنطا المنصورة أسوان الأقصر دمياط بورسعيد السويس الرياض جدة مكة المدينة دبي بغداد دمشق بيروت عمان القدس الخرطوم تونس الجزائر الرباط الدوحة الكويت مسقط صنعاء
أحمد محمد محمود علي حسن حسين يوسف إبراهيم إسماعيل عمر عثمان خالد طارق سعيد مصطفى عبدالله عبدالرحمن فاطمة عائشة خديجة زينب مريم سارة نور ليلى هدى منى سلمى ياسمين رنا دينا
السبت الأحد الاثنين الثلاثاء الأربعاء الخميس الجمعة يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر
""".split()
VERBS = """
كتب قرأ درس فهم علم سأل أجاب شرح حفظ نسي ذهب جاء دخل خرج وصل سافر رجع مشى جرى وقف جلس نام أكل شرب طبخ غسل فتح أغلق بدأ انتهى عمل صنع بنى رسم لعب فاز خسر باع اشترى دفع أخذ أعطى حمل وضع رفع نزل صعد
قال تكلم سمع رأى نظر شعر أحب كره ظن عرف وجد فقد بحث طلب ساعد شكر اعتذر وعد حاول نجح فشل استخدم استطاع استمر توقف تعلم تدرب تخرج تطور ازداد انخفض أصبح ظل كان يكون يعمل يكتب يقرأ يدرس يستخدم يحتاج يمكن يجب ينبغي
""".split()
SMALL = """
في من إلى على عن مع بين تحت فوق أمام خلف قبل بعد عند منذ حتى خلال حول ضد نحو دون غير سوى كل بعض أي هذا هذه ذلك تلك هؤلاء الذي التي الذين هو هي هم نحن أنا أنت ما ماذا متى أين كيف لماذا هل لا لم لن قد لقد إن أن كأن لكن لعل ليت إذا لو ثم أو أم بل حيث كما أيضا فقط جدا دائما أبدا ربما غالبا أكثر أقل أول آخر واحد اثنان ثلاثة أربعة خمسة ستة سبعة ثمانية تسعة عشرة مئة ألف مليون
كبير صغير طويل قصير واسع ضيق سريع بطيء قوي ضعيف جديد قديم جميل سهل صعب قريب بعيد كثير قليل مهم بسيط واضح دقيق ممكن صحيح مفتوح مغلق عربي مصري عالمي محلي رسمي خاص عام
""".split()
BEFORE = ["", "", "", "ال", "ال", "ال", "و", "وال", "بال", "ب", "ك", "ف", "كال", "فال"]
AFTER = ["", "", "", "ه", "ها", "هم", "نا", "كم", "ي", "ات", "ون", "ين", "ان"]


def split_words(share: float = 0.15, seed: int = 11) -> tuple[list[str], list[str]]:
    """Two lists without a word in common: one to learn from, and one kept for the tests."""
    stems = sorted(set(NOUNS + VERBS + SMALL))
    random.Random(seed).shuffle(stems)
    cut = round(len(stems) * share)
    return stems[cut:], stems[:cut]


class Writer:
    """Writes lines nobody wrote before."""

    def __init__(self, stems: list[str], chance: random.Random, invented: float = 0.0):
        self.stems, self.chance, self.invented = stems, chance, invented

    def word(self) -> str:
        chance = self.chance
        if chance.random() < self.invented:
            # Letters thrown together, so the network has to look at the shapes and cannot lean on words it knows.
            return "".join(chance.choice(LETTERS) for _ in range(chance.randint(2, 8)))
        stem = chance.choice(self.stems)
        if stem.startswith("ال") or len(stem) < 3:
            return stem
        before, after = chance.choice(BEFORE), chance.choice(AFTER)
        if after:
            stem = stem[:-1] + "ت" if stem.endswith("ة") else stem[:-1] + "ا" if stem.endswith("ى") else stem
        if before.endswith("لال"):
            before = before[:-1]
        return before + stem + after

    def number(self) -> str:
        chance = self.chance
        digits = "0123456789" if chance.random() < 0.5 else "٠١٢٣٤٥٦٧٨٩"
        run = lambda most: "".join(chance.choice(digits) for _ in range(chance.randint(1, most)))
        kind = chance.random()
        return run(6) if kind < 0.6 else f"{run(3)}.{run(2)}" if kind < 0.75 else f"{run(2)}/{run(2)}/{run(4)}" if kind < 0.9 else f"{run(2)}:{run(2)}"

    def line(self, most: int = 6) -> str:
        chance = self.chance
        parts = [self.number() if chance.random() < 0.12 else self.word() for _ in range(chance.randint(1, most))]
        text = parts[0]
        for part in parts[1:]:
            mark = chance.random()
            text += ("، " if mark < 0.07 else " - " if mark < 0.09 else ": " if mark < 0.11 else " ") + part
        end = chance.random()
        return text + ("." if end < 0.15 else "؟" if end < 0.19 else "!" if end < 0.22 else "")
