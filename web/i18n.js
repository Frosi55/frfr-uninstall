const TEXT = {
  en: {
    nav: { apps: 'Programs' }, safe: 'Nothing is removed until you approve it. Registry keys are backed up before they are deleted.',
    title: 'Installed programs', search: 'Search', all: 'All', stale: 'Not opened for months', unused: 'Not opened for months', big: 'Over 1 GB',
    sort: { size: 'Largest first', used: 'Oldest use first', name: 'By name' }, loading: 'Reading your programs…', empty: 'Nothing here.',
    used: d => (d < 1 ? 'Opened today' : d === 1 ? 'Opened yesterday' : d < 60 ? `Opened ${d} days ago` : `Last opened ${Math.round(d / 30)} months ago`), unknown: 'Last use not known',
    count: (n, s) => `${n} programs${s ? ` · ${s}` : ''}`, picked: (n, s) => `${n} selected · ${s}`, remove: 'Uninstall', clear: 'Clear',
    admin: 'Without administrator rights, some leftovers cannot be removed.', adminGo: 'Restart as administrator',
    ask: { title: n => (n === 1 ? 'Uninstall this program?' : `Uninstall ${n} programs?`), text: 'The uninstaller of each program opens in turn. Follow it, then FrFr Uninstall looks for leftovers and shows them to you before it deletes anything.', go: 'Start' },
    job: { running: 'Uninstalling', scanning: 'Looking for leftovers…', review: 'Leftovers', removing: 'Removing leftovers…', done: 'Finished' },
    hint: 'Follow the uninstaller window. If you closed it or cancelled, press Skip.', skip: 'Skip this one', stop: 'Stop after this',
    status: { waiting: 'Waiting', running: 'Running', removed: 'Uninstalled', kept: 'Still installed', broken: 'Uninstaller missing' },
    found: 'Left behind by the programs you uninstalled. Check the list before you delete.', clean: 'No leftovers were found.', removeLeft: n => `Delete ${n}`, finish: 'Finish',
    kind: { folder: 'Folder', file: 'File', registry: 'Registry' }, needAdmin: 'Needs administrator',
    sure: { title: 'Delete the selected leftovers?', text: 'Files and folders are deleted for good and do not go to the Recycle Bin. Registry keys are backed up first.', go: 'Delete' },
    result: r => `Freed ${r.size}. Removed ${r.deleted} files and ${r.keys} registry keys.`, skipped: n => `${n} could not be removed. They may be in use.`, backups: 'Open backups'
  },
  ar: {
    nav: { apps: 'البرامج' }, safe: 'ما ينحذف شي إلا بعد موافقتك. ومفاتيح الريجستري تنحفظ لها نسخة قبل الحذف.',
    title: 'البرامج المثبتة', search: 'ابحث', all: 'الكل', stale: 'ما فتحته من شهور', unused: 'ما فتحتها من شهور', big: 'أكبر من 1 قيقا',
    sort: { size: 'الأكبر أول', used: 'الأقدم استخدام أول', name: 'حسب الاسم' }, loading: 'نقرأ برامجك…', empty: 'ما فيه شي هنا.',
    used: d => (d < 1 ? 'فتحته اليوم' : d === 1 ? 'فتحته أمس' : d === 2 ? 'فتحته قبل يومين' : d < 60 ? `فتحته قبل ${d} ${d < 11 ? 'أيام' : 'يوم'}` : Math.round(d / 30) === 2 ? 'آخر مرة فتحته قبل شهرين' : `آخر مرة فتحته قبل ${Math.round(d / 30)} ${Math.round(d / 30) < 11 ? 'شهور' : 'شهر'}`), unknown: 'ما نعرف متى آخر مرة',
    count: (n, s) => `${n} برنامج${s ? ` · ${s}` : ''}`, picked: (n, s) => `المحدد ${n} · ${s}`, remove: 'احذف', clear: 'إلغاء التحديد',
    admin: 'بدون صلاحيات المدير، فيه بقايا ما نقدر نحذفها.', adminGo: 'شغّله كمدير',
    ask: { title: n => (n === 1 ? 'نحذف هذا البرنامج؟' : `نحذف ${n} برامج؟`), text: 'بيفتح برنامج الحذف حق كل واحد بالدور. كمّل معه، وبعدها يدور FrFr Uninstall على البقايا ويوريك إياها قبل ما يحذف شي.', go: 'ابدأ' },
    job: { running: 'جاري الحذف', scanning: 'ندور على البقايا…', review: 'البقايا', removing: 'نحذف البقايا…', done: 'خلصنا' },
    hint: 'كمّل مع نافذة الحذف اللي فتحت. إذا سكرتها أو لغيت، اضغط تخطى.', skip: 'تخطى هذا', stop: 'وقف بعد هذا',
    status: { waiting: 'ينتظر دوره', running: 'شغال', removed: 'انحذف', kept: 'باقي مثبت', broken: 'برنامج الحذف مفقود' },
    found: 'هذي الأشياء تركتها البرامج اللي حذفتها. شيك على القائمة قبل ما تحذف.', clean: 'ما لقينا بقايا.', removeLeft: n => `احذف ${n}`, finish: 'إنهاء',
    kind: { folder: 'مجلد', file: 'ملف', registry: 'ريجستري' }, needAdmin: 'يحتاج مدير',
    sure: { title: 'نحذف البقايا المحددة؟', text: 'الملفات والمجلدات تنحذف نهائيًا وما تروح لسلة المحذوفات. ومفاتيح الريجستري نحفظ لها نسخة أول.', go: 'احذف' },
    result: r => `توفر ${r.size}. انحذف ${r.deleted} ملف و${r.keys} مفتاح ريجستري.`, skipped: n => `${n} ما انحذفت، ممكن تكون مستخدمة الحين.`, backups: 'افتح النسخ الاحتياطية'
  }
};
