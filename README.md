# ذِكر. — نشر آلي مجاني (GitHub Actions + Instagram API)

الهوية: «النقطة» في ذِكر. تصير شمس الصباح، وغروب المساء، وقمر الليل. كل يوم 3 منشورات تلقائياً (بتوقيت الرياض): أذكار الصباح 6:30ص، أذكار المساء 5:00م، آية 9:00م.
ينشر **فقط** الصفوف اللي حالتها `approved` في `content.csv`. نص القرآن يُسحب حرفياً من ملف QuranEnc برقم السورة والآية، وما أحد يكتبه يدوي.

## التجهيز لمرة وحدة (كله مجاني)
1. **GitHub:** أنشئ حساب، وارفع هذا المجلد كـ repository **Public** (لازم Public عشان انستقرام يقدر يقرأ رابط الصورة، وActions تصير مجانية بلا حد).
2. **حساب انستقرام:** حوّل theker2003 إلى Professional (Creator أو Business) من الإعدادات.
3. **Meta for Developers:** developers.facebook.com ← Create App ← نوع Business ← أضف منتج **Instagram** ← "API setup with Instagram login" ← Add account (theker2003) ← Generate token.
   - انسخ الـ **Access token** و **Instagram User ID**.
   - الصلاحيات المطلوبة: `instagram_business_basic`, `instagram_business_content_publish`.
   - التطبيق يبقى في وضع Development، وهذا يكفي لحسابك الشخصي.
4. **Secrets في GitHub:** Settings ← Secrets and variables ← Actions ← New secret:
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
   - `GH_PAT` (Fine-grained token لهذا الـ repo بصلاحية Secrets: Read & write) عشان تجديد التوكن كل 10 أيام تلقائياً.
5. **تجربة:** Actions ← Post to Instagram ← Run workflow ← اختر slot وخل dry_run مفعّل ← حمّل الـ preview وشوف الصورة. بعدها شغّله بدون dry_run.

## الاعتماد والمحتوى
- افتح `content.csv` وغيّر `status` من `draft` إلى `approved` للي راجعته.
- **الأذكار:** من الموقع الرسمي لحصن المسلم (hisnmuslim.com، باب أذكار الصباح والمساء) محفوظة حرفياً في `hisnmuslim_27_morning_evening.json` وتم التحقق منها بالـ SHA-256. `content.csv` مستخرج منها آلياً بدون أي تعديل في النص، وكلها `approved`، وتدور يومياً بلا نهاية. الأذكار اللي المصدر يعطي صيغة المساء فيها ناقصة (...) تنزل في الصباح بس.
- **الآيات (تلقائي):** كل ليلة الآية التالية بترتيب المصحف من الفاتحة، تنسحب حرفياً من ملف المصحف. الآيات الأطول من 300 حرف (تقريباً 9%) تُتخطّى لأنها ما تنقرأ في صورة وحدة. تقدر تضيف آية معيّنة كصف `kind=quran` بحالة `approved` وتنشر قبل الترتيب، أو توقف التلقائي بمتغيّر `AYAH_MODE=manual`.
- `slot`: `morning` / `evening` / `both` / `ayah`.
- بديل أسهل من الجوال: حط المحتوى في Google Sheet ← File ← Share ← Publish to web ← CSV، وحط الرابط في متغيّر `CONTENT_CSV_URL` (Settings ← Variables).

## ملاحظات
- أوقات GitHub المجدولة ممكن تتأخر دقائق.
- اللي انتشر يتسجّل في `state/posted.csv` وما يتكرر.
- إذا خلص المحتوى المعتمد لفترة، ما ينشر شيء.
