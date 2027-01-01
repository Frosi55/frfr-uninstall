# FrFr Uninstall

Shows the Windows programs you haven't opened in months, and removes several at once along with their leftovers.

English and Arabic interface, light and dark mode.

[العربية](#بالعربي)

## Download

Get `FrFrUninstall.exe` from the [latest release](../../releases/latest) and run it. Nothing to install. The exe is not code-signed, so SmartScreen may warn you the first time: click **More info** then **Run anyway**.

## How it works

1. Pick the programs. You can show only the large ones, or the ones you haven't opened in three months.
2. Each program's own uninstaller opens in turn.
3. The app looks for leftovers and shows them in one list. Nothing in it is deleted until you approve.
4. Registry keys are backed up before they are deleted, and you can open the backups from the app.

## Limits

- Last use comes from Windows records and Steam. With no record the app says it doesn't know, which doesn't mean you don't use the program.
- Some leftovers need the app to run as administrator.
- Leftover files and folders are deleted permanently. They don't go to the Recycle Bin.

The app is written in Python, and sizes are measured in C# for speed (`native/FolderSizes.cs`).

## Build from source

```powershell
.\build.ps1
```

The exe ends up in `dist\FrFrUninstall.exe` with its SHA-256 next to it.

Tests:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests
```

---

<div dir="rtl">

## بالعربي

برنامج ويندوز يوريك البرامج اللي ما فتحتها من شهور، ويحذف كذا برنامج مرة وحدة مع بقاياها.

الواجهة عربي وإنجليزي، وفيها وضع فاتح وداكن.

### التحميل

نزّل `FrFrUninstall.exe` من [آخر إصدار](../../releases/latest) وشغّله، ما يحتاج تثبيت. الملف مو موقّع، فممكن SmartScreen ينبهك أول مرة: اضغط **More info** وبعدها **Run anyway**.

### كيف يشتغل

1. تختار البرامج. تقدر تعرض الكبيرة بس، أو اللي ما فتحتها من ثلاث شهور.
2. يفتح برنامج الحذف الأصلي حق كل واحد بالدور.
3. يدور على البقايا ويوريك إياها في قائمة وحدة. ما ينحذف شي منها إلا بعد موافقتك.
4. مفاتيح الريجستري تنحفظ لها نسخة قبل الحذف، وتفتحها من زر **افتح النسخ الاحتياطية**.

### حدوده

- آخر استخدام ياخذه من سجل الويندوز وSteam. إذا ما فيه سجل يكتب **ما نعرف متى آخر مرة**، وهذا ما يعني إنك ما تستخدمه.
- بعض البقايا تحتاج تشغيل البرنامج كمدير.
- البقايا من ملفات ومجلدات تنحذف نهائيًا وما تروح لسلة المحذوفات.

الواجهة بايثون، وحساب الأحجام بـ C# عشان السرعة (`native/FolderSizes.cs`).

### البناء

```powershell
.\build.ps1
```

والاختبارات:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests
```

</div>
