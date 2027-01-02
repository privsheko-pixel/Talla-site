// Ready-made wording per occasion: the line above the names, and a message to the guests.
// Each entry: [tag, Arabic, English]. Verses and prayers are the ones families usually print on invitations.
export const TAGS = { eg: 'مصري', gulf: 'خليجي', fus: 'فصحى', dua: 'آية ودعاء', love: 'رومانسي' };

const V_SPOUSES = 'وَمِنْ آيَاتِهِ أَنْ خَلَقَ لَكُم مِّنْ أَنفُسِكُمْ أَزْوَاجًا لِّتَسْكُنُوا إِلَيْهَا وَجَعَلَ بَيْنَكُم مَّوَدَّةً وَرَحْمَةً';
const V_SPOUSES_EN = 'Among His signs is that He created spouses for you from among yourselves, that you may find peace in them, and He placed love and mercy between you.';
const DUA = 'بارك الله لكما وبارك عليكما وجمع بينكما في خير';
const DUA_EN = 'May God bless you both, shower His blessings upon you, and unite you in goodness.';

export const LINES = {
  wedding: [
    ['eg', 'بكل الحب، بندعوكم لحفل زفاف', 'Together with their families, invite you to celebrate their wedding'],
    ['eg', 'فرحتنا متكملش غير بيكم، مستنيينكم في فرح', 'Our joy is not complete without you. Join us at the wedding of'],
    ['eg', 'نورونا في ليلة العمر', 'Light up the night of a lifetime of'],
    ['gulf', 'يتشرفون بدعوتكم لحضور حفل زواج', 'Request the honour of your presence at the wedding of'],
    ['gulf', 'حيّاكم الله في ليلة زواج', 'You are warmly welcome at the wedding night of'],
    ['gulf', 'بكل الود نتشرف بدعوتكم لحفل زفاف', 'With warm regards, we are honoured to invite you to the wedding of'],
    ['fus', 'يسرّنا دعوتكم لمشاركتنا فرحة زفاف', 'We are delighted to invite you to share the joy of the wedding of'],
    ['dua', 'وجعل بينكم مودة ورحمة', 'And He placed love and mercy between them'],
    ['dua', DUA, DUA_EN],
    ['love', 'قلبين، وحكاية، وليلة استنيناها كتير', 'Two hearts, one story, and a night we have long waited for'],
    ['love', 'الحكاية اللي بدأت بنظرة، بتكمل الليلة', 'The story that began with a glance continues tonight']
  ],
  engage: [
    ['eg', 'تعالوا نفرح سوا بخطوبة', 'Join us to celebrate the engagement of'],
    ['eg', 'أول خطوة في الحكاية، ونفسنا تكونوا معانا', 'The first step of our story, and we want you there'],
    ['eg', 'الدبل اتلبست والفرحة بدأت', 'The rings are on and the celebration begins'],
    ['gulf', 'يسعدنا دعوتكم لحفل خطوبة', 'We are pleased to invite you to the engagement of'],
    ['gulf', 'بقلوب مليانة فرح، ندعوكم لحضور خطوبة', 'With hearts full of joy, we invite you to the engagement of'],
    ['fus', 'بكل المحبة ندعوكم لمشاركتنا خطوبة', 'With love, we invite you to share the engagement of'],
    ['dua', 'اللهم بارك لهما واجمع بينهما على خير', 'May God bless them and bring them together in goodness'],
    ['love', 'قالت نعم، وبدأت أحلى حكاية', 'She said yes, and the sweetest story began']
  ],
  katb: [
    ['eg', 'بندعوكم لحضور كتب كتاب', 'You are invited to the marriage contract of'],
    ['eg', 'على سنة الله ورسوله، نتشرف بحضوركم كتب كتاب', 'In the tradition of our faith, we would be honoured by your presence at the marriage contract of'],
    ['eg', 'وأخيرًا هنكتب الكتاب، ونفسنا تشهدوا معانا', 'At last, the contract will be signed. Come witness it with us'],
    ['gulf', 'يتشرفون بدعوتكم لحضور عقد قران', 'Request the honour of your presence at the marriage contract of'],
    ['gulf', 'ندعوكم لحضور ملكة', 'We invite you to the milka of'],
    ['fus', 'يسعدنا دعوتكم لحضور عقد قران', 'We are pleased to invite you to the marriage contract of'],
    ['dua', 'ومن آياته أن خلق لكم من أنفسكم أزواجًا', 'Among His signs is that He created spouses for you from among yourselves'],
    ['dua', DUA, DUA_EN]
  ],
  henna: [
    ['eg', 'بندعوكم لليلة حنّة', 'Join us for the henna night of'],
    ['eg', 'حنّة وزغاريط ورقص، ومستنيينكم', 'Henna, joy and dancing, and we are waiting for you'],
    ['gulf', 'حيّاكم الله في ليلة الحنّاء', 'Welcome to the henna night of'],
    ['gulf', 'ندعوكم لمشاركتنا ليلة حنّاء', 'We invite you to share the henna night of'],
    ['fus', 'يسرّنا دعوتكم لليلة الحنّاء', 'We are delighted to invite you to the henna night of'],
    ['love', 'الحنّة على إيديها، والفرحة في قلوبنا', 'Henna on her hands, and joy in our hearts']
  ],
  sebou: [
    ['eg', 'نوّر الدنيا! بندعوكم لسبوع', 'A new light arrived! Celebrate the sebou of'],
    ['eg', 'أهلًا بأحلى ضيف، تعالوا نحتفل بسبوع', 'Welcome to our sweetest guest. Celebrate the sebou of'],
    ['gulf', 'الحمد لله على السلامة، ندعوكم للاحتفال بقدوم', 'Thank God for a safe arrival. Celebrate the arrival of'],
    ['gulf', 'ندعوكم لحضور عقيقة', 'We invite you to the aqiqah of'],
    ['fus', 'يسعدنا دعوتكم لمشاركتنا فرحة قدوم', 'We are happy to invite you to celebrate the arrival of'],
    ['dua', 'المال والبنون زينة الحياة الدنيا', 'Wealth and children are the adornment of this life']
  ],
  bday: [
    ['eg', 'بندعوكم لعيد ميلاد', 'You are invited to the birthday of'],
    ['eg', 'سنة جديدة وفرحة جديدة، تعالوا نحتفل بـ', 'A new year and a new joy. Come celebrate'],
    ['eg', 'التورتة جاهزة والشموع مستنياكم! عيد ميلاد', 'The cake is ready and the candles are waiting! The birthday of'],
    ['gulf', 'ندعوكم لحضور حفل عيد ميلاد', 'We invite you to the birthday party of'],
    ['gulf', 'حيّاكم الله في يوم ميلاد', 'Welcome to the birthday of'],
    ['love', 'كل سنة وانت أحلى حاجة حصلتلنا', 'Every year, you are the best thing that happened to us']
  ],
  grad: [
    ['eg', 'بندعوكم لحفلة تخرّج', 'Celebrate the graduation of'],
    ['eg', 'تعب السنين خلص بفرحة، تعالوا نحتفل بتخرّج', 'Years of hard work end in joy. Celebrate the graduation of'],
    ['gulf', 'ندعوكم لمشاركتنا فرحة تخرّج', 'We invite you to share the joy of the graduation of'],
    ['gulf', 'يسرّنا دعوتكم لحفل تخرّج', 'We are pleased to invite you to the graduation party of'],
    ['fus', 'بكل فخر واعتزاز، ندعوكم لحفل تخرّج', 'With pride, we invite you to the graduation of'],
    ['dua', 'وقل ربِّ زدني علمًا', 'And say: My Lord, increase me in knowledge']
  ],
  gather: [
    ['eg', 'مستنيينكم في', 'You are warmly invited to'],
    ['eg', 'اللمّة الحلوة متكملش من غيركم', 'The gathering is not complete without you'],
    ['eg', 'عزومة رمضان، ومستنيينكم على الفطار', 'A Ramadan iftar, and we saved you a seat'],
    ['gulf', 'حيّاكم الله في غبقة رمضانية', 'Welcome to a Ramadan ghabga'],
    ['gulf', 'ندعوكم لسحور رمضاني', 'We invite you to a Ramadan suhoor'],
    ['gulf', 'يسعدنا حضوركم في', 'We would be happy to have you at'],
    ['fus', 'يسرّنا دعوتكم إلى', 'We are delighted to invite you to'],
    ['eg', 'عيد سعيد! تعالوا نتجمع في', 'Happy Eid! Let us get together at'],
    ['eg', 'نبدأ السنة الجديدة سوا في', 'Let us start the new year together at'],
    ['eg', 'كريسماس سعيد! مستنيينكم في', 'Merry Christmas! Join us at'],
    ['gulf', 'نستقبل العام الجديد سوا في', 'Let us welcome the new year together at']
  ]
};

// the line a Gulf design's card shows when the hosts haven't picked one: the occasion's first Gulf line that suits any
// time of year (not a Ramadan ghabga or suhoor, not the new year)
export const gulfLine = (occ) => ((LINES[occ] || []).find(([k, a]) => k === 'gulf' && !/رمضان|غبقة|سحور|العام الجديد/.test(a)) || [])[1] || '';

export const MESSAGES = {
  wedding: [
    ['eg', 'بكل الحب، بندعوكم تشاركونا فرحتنا. وجودكم هو أحلى هدية.', 'With all our love, we invite you to share our joy. Your presence is the best gift.'],
    ['eg', 'فرحتنا مش هتكمل غير لما نشوفكم. مستنيينكم تنوّروا ليلتنا.', 'Our joy will not be complete until we see you. We are waiting for you to light up our night.'],
    ['gulf', 'يسعدنا ويشرفنا حضوركم، فحضوركم يكمّل فرحتنا. ودامت الأفراح في دياركم عامرة.', 'Your presence would honour us and complete our joy. May your homes always be full of happiness.'],
    ['gulf', 'حضوركم يسعدنا، وجنة الأطفال منازلهم.', 'Your presence delights us. Kindly, an adults-only celebration.'],
    ['fus', 'نتشرف بدعوتكم لمشاركتنا ليلة العمر، راجين أن تكونوا أول المهنئين.', 'We are honoured to invite you to share the night of our lives, and hope you will be among the first to celebrate with us.'],
    ['dua', V_SPOUSES, V_SPOUSES_EN],
    ['love', 'اتقابلنا صدفة، واخترنا بعض كل يوم من بعدها. والليلة بنبدأ أحلى فصل، وعايزينكم معانا.', 'We met by chance and have chosen each other every day since. Tonight our best chapter begins, and we want you there.']
  ],
  engage: [
    ['eg', 'أول خطوة في حكايتنا، ومش متخيلين نخطيها من غيركم.', 'The first step of our story, and we cannot imagine taking it without you.'],
    ['gulf', 'يسعدنا مشاركتكم فرحتنا بالخطوبة، وحضوركم شرف لنا.', 'We would love to share the joy of our engagement with you. Your presence honours us.'],
    ['fus', 'بقلوب فرحة ندعوكم لمشاركتنا بداية الحكاية.', 'With joyful hearts, we invite you to share the beginning of our story.'],
    ['love', 'قالت نعم، والباقي حكاية هنكتبها سوا.', 'She said yes, and the rest is a story we will write together.'],
    ['dua', 'اللهم بارك لهما واجمع بينهما على خير.', 'May God bless them and bring them together in goodness.']
  ],
  katb: [
    ['dua', DUA, DUA_EN],
    ['dua', V_SPOUSES, V_SPOUSES_EN],
    ['eg', 'على سنة الله ورسوله بنكتب كتابنا، ونفسنا تشهدوا الفرحة معانا.', 'In the tradition of our faith we sign our marriage contract, and we would love you to witness our joy.'],
    ['gulf', 'يتشرف أهل العروسين بدعوتكم لحضور عقد القران، وحضوركم يزيدنا شرفًا.', 'The families of the bride and groom are honoured to invite you to the marriage contract.'],
    ['fus', 'نتشرف بحضوركم ومشاركتكم لنا هذه اللحظة المباركة.', 'We would be honoured by your presence at this blessed moment.']
  ],
  henna: [
    ['eg', 'ليلة حنّة وزغاريط وأغاني، ومن غيركم مش هتحلى.', 'A night of henna, joy and songs, and it will not be the same without you.'],
    ['gulf', 'حيّاكم الله في ليلة الحنّاء، ليلة الفرح والطرب.', 'Welcome to our henna night, a night of joy and music.'],
    ['fus', 'ندعوكم لليلة مليئة بالبهجة والألوان.', 'We invite you to a night full of joy and colour.']
  ],
  sebou: [
    ['eg', 'ربنا رزقنا بأحلى هدية، وعايزينكم تفرحوا معانا في السبوع.', 'God blessed us with the sweetest gift, and we want you to celebrate the sebou with us.'],
    ['eg', 'تعالوا نغني ونرش الملح ونفرح بالنونو.', 'Come sing, sprinkle the salt and celebrate our little one.'],
    ['gulf', 'الحمد لله الذي وهبنا، ندعوكم لمشاركتنا فرحة قدوم مولودنا.', 'Thanks be to God for His gift. We invite you to celebrate the arrival of our baby.'],
    ['dua', 'رَبِّ هَبْ لِي مِن لَّدُنكَ ذُرِّيَّةً طَيِّبَةً', 'My Lord, grant me from Yourself a good offspring.']
  ],
  bday: [
    ['eg', 'سنة جديدة من الضحك والحب، تعالوا نحتفل سوا.', 'A new year of laughter and love. Come celebrate with us.'],
    ['eg', 'التورتة والبالونات جاهزين، ناقصين انتو!', 'The cake and balloons are ready. All that is missing is you!'],
    ['gulf', 'يسعدنا حضوركم لمشاركتنا فرحة يوم الميلاد.', 'We would be happy to have you share the birthday joy with us.'],
    ['love', 'كل سنة وصاحب العيد نورنا وفرحتنا.', 'Another year of the one who lights up our lives.']
  ],
  grad: [
    ['eg', 'سنين تعب وسهر، ودلوقتي وقت الفرحة. شاركونا.', 'Years of hard work and late nights, and now it is time to celebrate. Join us.'],
    ['gulf', 'بكل فخر نحتفل بالتخرج، ويسعدنا حضوركم.', 'With pride we celebrate this graduation, and would be happy to have you with us.'],
    ['fus', 'إلى من كانوا السند، ندعوكم لمشاركتنا لحظة الفخر.', 'To those who were our support, we invite you to share this proud moment.']
  ],
  gather: [
    ['eg', 'اللمّة الحلوة ناقصاكم. مستنيينكم.', 'The gathering is missing you. We are waiting.'],
    ['eg', 'سنة جديدة، وأحلى بداية ليها إننا نكون مع بعض. مستنيينكم قبل الساعة ١٢.', 'A new year, and the best way to start it is together. See you before midnight.'],
    ['eg', 'كريسماس سعيد عليكم وعلى بيتكم. تعالوا نفرح ونولّع الشجرة سوا.', 'Merry Christmas to you and your home. Come celebrate and light the tree with us.'],
    ['gulf', 'حيّاكم الله، البيت بيتكم والمجلس عامر بكم.', 'You are most welcome. Our home is yours, and our majlis is brighter with you.'],
    ['gulf', 'رمضان كريم! يسعدنا تجمعكم على مائدة الإفطار.', 'Ramadan Kareem! We would love to gather with you at our iftar table.'],
    ['fus', 'كل عام وأنتم بخير، تعالوا نجتمع ونفرح سوا.', 'Happy holidays. Let us gather and celebrate together.']
  ]
};
