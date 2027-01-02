import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Invitation, Opener, Icon, useNow, Mark, copyText } from './components.jsx';
import { designById, occById, fmtDate, fmtTime, arNum, musicUrl, artOf, loadDesigns, eventOver, styleOf } from './designs.js';
import { gulfDate, gulfTime } from './when.js';
import { api, initPixels, track, shrinkImage, blobToB64, errText } from './api.js';
import { getMyRsvp, saveMyRsvp, getPreview, demoContent, ls, streamOk, platformOf, farOf, telOf, waMobile } from './store.js';
import { qrPath } from './qr.js';
import { VotePage } from './vote.jsx';
import { asksOf, unanswered } from './asks.js';
import { newsOf, onHold, movesOf, newsHead, dateOf, placeOf } from './news.js';
import { cleanColors, colorName, COLOR_WORDS } from './partycolors.js';

// «صوّر بكادر الفرح»: the occasion's word for the photo frame button
const FRAME_OCC = { wedding: 'الفرح', engage: 'الخطوبة', katb: 'كتب الكتاب', henna: 'الحنّة', sebou: 'السبوع', bday: 'عيد الميلاد', grad: 'التخرّج', gather: 'اللمّة' };
// «صوّر بإطار العرس»: the same in Gulf words
const FRAME_OCC_GULF = { wedding: 'العرس', engage: 'الخطوبة', katb: 'الملكة', henna: 'الحنّاء', bday: 'عيد الميلاد', grad: 'التخرّج' };
// 2 فردين، 3 to 10 أفراد، and فرد after that (Gulf: شخصين، أشخاص، شخص)
const folks = (n, gulf) => (n === 2 ? (gulf ? 'شخصين' : 'فردين') : `${arNum(n)} ${n % 100 >= 3 && n % 100 <= 10 ? (gulf ? 'أشخاص' : 'أفراد') : gulf ? 'شخص' : 'فرد'}`);
const T = {
  ar: {
    days: 'يوم', hours: 'ساعة', mins: 'دقيقة', secs: 'ثانية', until: 'فاضل على اليوم الكبير', story: 'حكايتنا', program: 'برنامج اليوم', place: 'المكان',
    map: 'الاتجاهات', cal: 'ضيفها للتقويم', gcal: 'تقويم جوجل', rsvp: 'هتشرّفنا؟', name: 'اسمك', yes: 'جاي إن شاء الله', maybe: 'لسه مش متأكد', no: 'مش هقدر، ألف مبروك',
    with: 'هتكونوا كام فرد؟', note: 'كلمة لأصحاب الفرح (اختياري)', send: 'ابعت ردّي', sending: 'بيتبعت…', thanks: 'اتسجّل ردّك، شكرًا!', change: 'غيّر ردّك', made: 'اتعملت بحب على طلّة',
    demo: 'دي دعوة تجريبية. اعمل دعوتك', preview: 'دي معاينة دعوتك قبل النشر', hosts: 'بدعوة من', rsvpNote: 'ردّك بيوصل لأصحاب الدعوة على طول.', rsvpBy: 'ياريت تردّ قبل',
    dress: 'الدريس كود', welcome: 'أهلًا', table: 'ترابيزتك رقم', seats: 'معمول حسابك', seatsN: folks, pass: 'كود دخولك',
    passNote: 'وريه على الباب يوم الفرح. خد سكرين شوت عشان يبقى معاك.', gifts: 'قايمة الهدايا', giftsNote: 'لو حابب تجيب هدية، اختار حاجة واحجزها عشان محدش يكررها.', reserve: 'هحجزها',
    reserved: 'محجوزة', yours: 'حجزتها انت', giftUndo: 'غيّرت رأيي', giftUndoQ: (g) => `تلغي حجزك لـ«${g}»؟ هترجع متاحة لباقي الضيوف.`, giftUndone: 'اتلغى الحجز، والهدية رجعت متاحة.', cash: 'هدية نقدي', copy: 'انسخ', copied: 'اتنسخ', ask: 'عندك سؤال؟', askPh: 'اكتب سؤالك…', askBtn: 'اسأل',
    noAns: 'السؤال ده مالوش رد جاهز.', askHost: 'اسأل أصحاب الفرح على واتساب', wishes: 'دفتر التهاني', wishPh: 'اكتب تهنئتك…', wishBtn: 'ابعت التهنئة',
    std: 'احفظوا الميعاد', stdNote: 'الدعوة الكاملة هتوصلكم قريب، بكل التفاصيل.', gallery: 'صورنا', album: 'ألبوم الفرح', albumNote: 'شاركونا صوركم ورسايلكم الصوتية من اليوم، كل الصور بتتجمع هنا.', addPhotos: 'ارفع صور', record: 'سجّل رسالة صوتية', stop: 'وقّف وابعت',
    uploading: 'بيترفع…', uploaded: 'اترفعت، شكرًا!', needName: 'اكتب اسمك الأول', yourName: 'اسمك', demoOnly: 'الرفع شغال في الدعوة الحقيقية بعد النشر.',
    frameBtn: (o) => `صوّر بكادر ${FRAME_OCC[o] || 'الصور'}`, frameNote: 'صورتكم في كادر فيه أسامينا وتاريخ اليوم، تنزّلوها ستوري أو تحطّوها هنا.',
    music: 'الموسيقى', playMusic: 'شغّل الموسيقى', replay: 'افتحها تاني', more: 'انزل لتحت', pendingT: 'الدعوة دي بتتجهز', pendingS: 'أصحاب الدعوة لسه بيجهّزوها. جرّب تفتح اللينك كمان شوية.',
    missingT: 'اللينك ده مش شغال', missingS: 'اتأكد إن اللينك كامل، أو اطلب لينك جديد من صاحب الدعوة.', hijri: 'هجري',
    afterK: 'شكرًا إنكم نوّرتونا 🤍', afterH: 'الفرحة كملت بيكم', afterP: 'صور اليوم ورسايلكم كلها في الألبوم تحت، ولو معاكم صور شاركونا بيها.', afterP2: 'كان يوم حلو، وكان أحلى بوجودكم.', afterBtn: 'شوف الصور',
    liveK: 'مش هتقدر تيجي؟', liveH: 'تابعونا بث مباشر', liveSoon: 'البث هيبدأ', liveNow: 'مباشر دلوقتي', liveNowH: 'البث شغال دلوقتي', liveWatch: 'اتفرّج على البث', liveOn: (p) => `اتفرّج على ${p}`,
    liveAfterK: 'فاتك اليوم؟', liveAfterH: 'تسجيل البث', liveAfterBtn: 'اتفرّج على التسجيل', liveDemo: 'لينك البث بيشتغل في الدعوة الحقيقية.', liveNo: 'تقدر تتابعنا بث مباشر',
    askLeft: (n) => (n === 1 ? 'فاضل سؤال من أصحاب الدعوة' : 'فاضل أسئلة من أصحاب الدعوة'), askGo: 'جاوب دلوقتي', askPh2: 'اكتب إجابتك…',
    newsK: 'تغيير مهم', newsAsk: 'ردّك كان قبل التغيير. لسه هتشرّفنا؟', newsYes: 'أيوه، لسه جاي', newsNo: 'مش هقدر', newsEdit: 'غيّر ردّي', newsWasNo: 'لو التغيير ده يناسبك، تقدر تغيّر ردّك.', newsOk: 'اتسجّل ردّك على الميعاد الجديد، شكرًا!', newsOkP: 'اتسجّل ردّك بعد التغيير، شكرًا!',
    newsCal: 'ضيف الميعاد الجديد للتقويم', newsWait: 'هنبلّغكم بالميعاد الجديد أول ما يتحدد. اللينك ده هيفضل شغال، وهتلاقوا فيه كل جديد.', newsSoon: 'الميعاد الجديد هيتبلّغ قريب', newsOff: 'بنعتذرلكم، اضطرينا نلغي المناسبة. شكرًا على محبتكم ووقوفكم جنبنا.',
    newsReload: 'حصل تغيير في المناسبة. بنحدّث الصفحة…', newsTalk: 'كلّمنا على واتساب', newsOld: 'رديت قبل التغيير',
    farH: 'جايين من بعيد؟', farStay: 'أماكن للإقامة', farRide: 'المواصلات', farMap: 'الخريطة', farBook: 'احجز', farWeb: 'شوف المكان', farCall: 'اتصل', farWa: 'واتساب',
    farAskStay: 'أصحاب الدعوة مرشّحين الأماكن دي للإقامة:', farAskRide: 'المواصلات:', farSee: 'شوف الأرقام واللينكات',
    v: 'ar', date: (x) => fmtDate(x, 'ar'), time: (x) => fmtTime(x, 'ar'), seeYou: (n) => (n > 1 ? `مستنيينكم، ${folks(n)}!` : 'مستنيينك!'), maybeT: 'عرّفهم أول ما تتأكد.', noT: 'شكرًا إنك عرّفتهم.',
    seeIt: 'شوفها', takenNow: 'حد حجزها قبلك بثواني.', wishSent: 'وصلت تهنئتك 🤍', noRec: 'المتصفح ده مش بيدعم التسجيل.', mic: 'اسمح بالمايك عشان تسجّل.', fewer: 'أقل', more1: 'أكتر',
    samples: [{ mid: 's1', by: 'خالتو منى', text: 'ألف مبروك يا حبايبي، ربنا يتمم بخير ويسعدكم.' }, { mid: 's2', by: 'عمرو', text: 'مبروك يا أبطال! أحلى ليلة إن شاء الله.' }]
  },
  // the Gulf voice, for Arabic pages of Gulf designs: the words Gulf invitations use (white Gulf, neither Egyptian nor stiff)
  gulf: {
    days: 'يوم', hours: 'ساعة', mins: 'دقيقة', secs: 'ثانية', until: 'باقي على اليوم الكبير', story: 'حكايتنا', program: 'برنامج الحفل', place: 'المكان',
    map: 'الاتجاهات', cal: 'أضفها للتقويم', gcal: 'تقويم جوجل', rsvp: 'تشرّفونا؟', name: 'اسمك', yes: 'حاضرين بإذن الله', maybe: 'للحين ما ندري', no: 'نعتذر، ألف مبروك',
    with: 'كم عددكم؟', note: 'كلمة لأصحاب الحفل (اختياري)', send: 'أرسل ردّي', sending: 'جاري الإرسال…', thanks: 'انحفظ ردّك، شكرًا!', change: 'غيّر ردّك', made: 'صُممت بحب على طلّة',
    demo: 'هذي دعوة تجريبية. سوّ دعوتك', preview: 'هذي معاينة دعوتك قبل النشر', hosts: 'بدعوة من', rsvpNote: 'ردّك يوصل لأصحاب الدعوة مباشرة.', rsvpBy: 'نتمنى ردّك قبل',
    dress: 'الدريس كود', welcome: 'حيّاكم الله', table: 'طاولتك رقم', seats: 'محجوز لكم', seatsN: (n) => folks(n, true), pass: 'رمز الدخول',
    passNote: 'اعرضه عند الباب يوم الحفل. خذ صورة للشاشة وخلّها معك.', gifts: 'قائمة الهدايا', giftsNote: 'إذا حاب تجيب هدية، اختر وحدة واحجزها حتى ما تتكرر.', reserve: 'أحجزها',
    reserved: 'محجوزة', yours: 'حجزتها أنت', giftUndo: 'غيّرت رأيي', giftUndoQ: (g) => `تلغي حجزك لـ«${g}»؟ بترجع متاحة لباقي الضيوف.`, giftUndone: 'انلغى الحجز، ورجعت الهدية متاحة.', cash: 'هدية نقدية', copy: 'انسخ', copied: 'تم النسخ', ask: 'عندك سؤال؟', askPh: 'اكتب سؤالك…', askBtn: 'اسأل',
    noAns: 'ما عندنا رد جاهز على هالسؤال.', askHost: 'اسأل أصحاب الحفل على الواتساب', wishes: 'دفتر التهاني', wishPh: 'اكتب تهنئتك…', wishBtn: 'أرسل التهنئة',
    std: 'احفظوا الموعد', stdNote: 'الدعوة الكاملة بتوصلكم قريب، بكل التفاصيل.', gallery: 'صورنا', album: 'ألبوم الحفل', albumNote: 'شاركونا صوركم ورسايلكم الصوتية من الحفل، وكل الصور تنجمع هنا.', addPhotos: 'ارفع صور', record: 'سجّل رسالة صوتية', stop: 'وقّف وأرسل',
    uploading: 'جاري الرفع…', uploaded: 'انرفعت، شكرًا!', needName: 'اكتب اسمك أول', yourName: 'اسمك', demoOnly: 'الرفع يشتغل في الدعوة الحقيقية بعد النشر.',
    frameBtn: (o) => `صوّر بإطار ${FRAME_OCC_GULF[o] || 'الحفل'}`, frameNote: 'صورتكم في إطار فيه أسماءنا وتاريخ الحفل، تنزّلونها ستوري أو تحطّونها هنا.',
    music: 'الموسيقى', playMusic: 'شغّل الموسيقى', replay: 'افتحها مرة ثانية', more: 'انزل تحت', pendingT: 'الدعوة قاعدة تتجهّز', pendingS: 'أصحاب الدعوة للحين يجهّزونها. جرّب تفتح الرابط بعد شوي.',
    missingT: 'هالرابط ما يشتغل', missingS: 'تأكد إن الرابط كامل، أو اطلب رابط جديد من صاحب الدعوة.', hijri: 'هجري',
    afterK: 'شكرًا على حضوركم 🤍', afterH: 'فرحتنا كملت فيكم', afterP: 'صور الحفل ورسايلكم كلها في الألبوم تحت، وإذا عندكم صور شاركونا فيها.', afterP2: 'كان يوم حلو، وزاد حلاوة بوجودكم.', afterBtn: 'شوف الصور',
    liveK: 'ما تقدر تحضر؟', liveH: 'تابعونا بث مباشر', liveSoon: 'البث يبدأ', liveNow: 'مباشر الحين', liveNowH: 'البث شغّال الحين', liveWatch: 'شوف البث', liveOn: (p) => `شوف البث على ${p}`,
    liveAfterK: 'فاتك الحفل؟', liveAfterH: 'تسجيل البث', liveAfterBtn: 'شوف التسجيل', liveDemo: 'رابط البث يشتغل في الدعوة الحقيقية.', liveNo: 'تقدر تتابعنا بث مباشر',
    askLeft: (n) => (n === 1 ? 'باقي سؤال من أصحاب الدعوة' : 'باقي أسئلة من أصحاب الدعوة'), askGo: 'جاوب الحين', askPh2: 'اكتب إجابتك…',
    newsK: 'تغيير مهم', newsAsk: 'ردّك كان قبل التغيير. للحين بتشرّفونا؟', newsYes: 'إيه، حاضرين بإذن الله', newsNo: 'ما نقدر', newsEdit: 'غيّر ردّي', newsWasNo: 'إذا التغيير يناسبك، تقدر تغيّر ردّك.', newsOk: 'انحفظ ردّك على الموعد الجديد، شكرًا!', newsOkP: 'انحفظ ردّك بعد التغيير، شكرًا!',
    newsCal: 'أضف الموعد الجديد للتقويم', newsWait: 'بنبلّغكم بالموعد الجديد أول ما يتحدد. هالرابط بيظل شغّال، وبتلقون فيه كل جديد.', newsSoon: 'الموعد الجديد قريبًا', newsOff: 'نعتذر منكم، اضطرينا نلغي المناسبة. شكرًا على محبتكم ووقفتكم معنا.',
    newsReload: 'صار تغيير في المناسبة. قاعدين نحدّث الصفحة…', newsTalk: 'كلّمنا على الواتساب', newsOld: 'رديت قبل التغيير',
    farH: 'جايين من بعيد؟', farStay: 'أماكن للإقامة', farRide: 'المواصلات', farMap: 'الخريطة', farBook: 'احجز', farWeb: 'شوف المكان', farCall: 'اتصل', farWa: 'واتساب',
    farAskStay: 'أصحاب الدعوة يرشّحون هالأماكن للإقامة:', farAskRide: 'المواصلات:', farSee: 'شوف الأرقام والروابط',
    v: 'gulf', date: gulfDate, time: gulfTime, seeYou: (n) => (n > 1 ? `ننتظركم، ${folks(n, true)}!` : 'ننتظرك!'), maybeT: 'علّمهم أول ما تتأكد.', noT: 'شكرًا إنك علّمتهم.',
    seeIt: 'شوفها', takenNow: 'أحد حجزها قبلك بثواني.', wishSent: 'وصلت تهنئتك 🤍', noRec: 'هالمتصفح ما يدعم التسجيل.', mic: 'اسمح باستخدام المايك حتى تقدر تسجّل.', fewer: 'أقل', more1: 'أكثر',
    samples: [{ mid: 's1', by: 'خالتي نورة', text: 'ألف مبروك يا الغالين، الله يتمم لكم على خير ويسعدكم.' }, { mid: 's2', by: 'عبدالله', text: 'مبروك! الله يديم الأفراح، وليلة حلوة إن شاء الله.' }]
  },
  en: {
    days: 'Days', hours: 'Hours', mins: 'Minutes', secs: 'Seconds', until: 'Until the big day', story: 'Our story', program: 'Schedule', place: 'Venue',
    map: 'Directions', cal: 'Add to calendar', gcal: 'Google Calendar', rsvp: 'Will you join us?', name: 'Your name', yes: 'Joyfully accept', maybe: 'Not sure yet', no: 'Regretfully decline',
    with: 'How many of you?', note: 'A note for the hosts (optional)', send: 'Send my reply', sending: 'Sending…', thanks: 'Your reply is saved. Thank you!', change: 'Change reply', made: 'Made with love on Talla',
    demo: 'This is a sample invitation. Make yours', preview: 'This is a preview before publishing', hosts: 'Hosted by', rsvpNote: 'Your reply goes straight to the hosts.', rsvpBy: 'Kindly reply by',
    dress: 'Dress code', welcome: 'Welcome', table: 'Your table', seats: 'Seats reserved', seatsN: (n) => `${n} guests`, pass: 'Your entry pass',
    passNote: 'Show it at the door on the day. Take a screenshot to keep it handy.', gifts: 'Gift list', giftsNote: 'If you would like to bring a gift, reserve one so nobody repeats it.', reserve: 'Reserve',
    reserved: 'Reserved', yours: 'Reserved by you', giftUndo: 'Changed my mind', giftUndoQ: (g) => `Cancel your reservation of “${g}”? It will be free again for the other guests.`, giftUndone: 'Reservation cancelled. The gift is free again.', cash: 'Cash gift', copy: 'Copy', copied: 'Copied', ask: 'Got a question?', askPh: 'Type your question…', askBtn: 'Ask',
    noAns: 'No ready answer for that one.', askHost: 'Ask the hosts on WhatsApp', wishes: 'Guestbook', wishPh: 'Write your wishes…', wishBtn: 'Send wishes',
    std: 'Save the date', stdNote: 'The full invitation will follow soon, with all the details.', gallery: 'Our photos', album: 'Event album', albumNote: 'Share your photos and voice messages from the day. Everything gathers here.', addPhotos: 'Upload photos', record: 'Record a voice message', stop: 'Stop & send',
    uploading: 'Uploading…', uploaded: 'Uploaded, thank you!', needName: 'Write your name first', yourName: 'Your name', demoOnly: 'Uploading works on the real invitation after publishing.',
    frameBtn: () => 'Take a framed photo', frameNote: 'Your photo in a frame with our names and the date, for your story or for this album.',
    music: 'Music', playMusic: 'Play music', replay: 'Open again', more: 'Scroll down', pendingT: 'This invitation is almost ready', pendingS: 'The hosts are still preparing it. Please try again a little later.',
    missingT: 'This link is not working', missingS: 'Make sure the link is complete, or ask the host for a new one.', hijri: 'Hijri',
    afterK: 'Thank you for coming 🤍', afterH: 'You made our day complete', afterP: 'All the photos and messages from the day are in the album below. If you took photos, please add them too.', afterP2: 'It was a beautiful day, and it was better with you there.', afterBtn: 'See the photos',
    liveK: 'Can\'t make it?', liveH: 'Watch us live', liveSoon: 'The stream starts', liveNow: 'Live now', liveNowH: 'We\'re live now', liveWatch: 'Watch the stream', liveOn: (p) => `Watch on ${p}`,
    liveAfterK: 'Missed the day?', liveAfterH: 'The stream recording', liveAfterBtn: 'Watch the recording', liveDemo: 'The stream link works on the real invitation.', liveNo: 'You can still watch us live',
    askLeft: (n) => (n === 1 ? 'One question left from the hosts' : 'A few questions left from the hosts'), askGo: 'Answer now', askPh2: 'Write your answer…',
    newsK: 'Important update', newsAsk: 'You replied before the change. Can you still come?', newsYes: 'Yes, I\'ll still be there', newsNo: 'I can\'t make it', newsEdit: 'Change my reply', newsWasNo: 'If the new plan works for you, you can change your reply.', newsOk: 'Your reply for the new date is saved. Thank you!', newsOkP: 'Your reply after the change is saved. Thank you!',
    newsCal: 'Add the new date to your calendar', newsWait: 'We\'ll share the new date as soon as it\'s set. This link stays the same and will always have the latest.', newsSoon: 'New date coming soon', newsOff: 'We\'re sorry, we had to cancel. Thank you for your love and understanding.',
    newsReload: 'The plan has just changed. Refreshing the page…', newsTalk: 'Message us on WhatsApp', newsOld: 'You replied before the change',
    farH: 'Coming from out of town?', farStay: 'Places to stay', farRide: 'Getting there', farMap: 'Map', farBook: 'Book', farWeb: 'See the place', farCall: 'Call', farWa: 'WhatsApp',
    farAskStay: 'The hosts suggest these places to stay:', farAskRide: 'Getting there:', farSee: 'See the numbers and links',
    v: 'en', date: (x) => fmtDate(x, 'en'), time: (x) => fmtTime(x, 'en'), seeYou: (n) => `See you there${n > 1 ? `, party of ${n}` : ''}!`, maybeT: 'Let them know when you decide.', noT: 'Thank you for letting them know.',
    seeIt: 'see it', takenNow: 'Someone reserved it just now.', wishSent: 'Your wishes were sent 🤍', noRec: 'Recording is not supported on this browser.', mic: 'Allow the microphone to record.', fewer: 'أقل', more1: 'أكتر',
    samples: [{ mid: 's1', by: 'خالتو منى', text: 'ألف مبروك يا حبايبي، ربنا يتمم بخير ويسعدكم.' }, { mid: 's2', by: 'عمرو', text: 'مبروك يا أبطال! أحلى ليلة إن شاء الله.' }]
  }
};
// the page's words: English, Gulf (an Arabic page of a Gulf design, or content that says so, like a Gulf demo) or Egyptian
const GULF_ST = ['sa', 'kw', 'ae', 'gulf'];
const pageVoice = (d, lang) => (lang === 'en' ? 'en' : d.voice === 'gulf' ? 'gulf' : d.voice === 'eg' ? 'ar' : GULF_ST.includes(styleOf(designById(d.design))) ? 'gulf' : 'ar');
// a Gulf title says the occasion the Gulf way («زواج لمى وفارس»، «ملكة نورة وبدر»); a gathering is its own name
const OCC_GULF = { wedding: 'زواج', engage: 'خطوبة', katb: 'ملكة', henna: 'حنّاء', sebou: 'قدوم', bday: 'عيد ميلاد', grad: 'تخرّج', gather: '' };
const titleOf = (d, lang = 'ar') => { const o = occById(d.occ); const a = d.n1 || o.d1; const b = d.n2 || o.d2; if (lang === 'gulf') return `${OCC_GULF[o.id] ? OCC_GULF[o.id] + ' ' : ''}${d.hideBride && o.two ? b : a}${o.two && !d.hideBride ? ' و' + b : ''}`; return lang === 'en' ? `${o.en} · ${a}${o.two && !d.hideBride ? ' & ' + b : ''}` : `${o.ar} ${d.hideBride && o.two ? b : a}${o.two && !d.hideBride ? ' و' + b : ''}`; };
const num = (v, lang) => (lang === 'en' ? String(v) : arNum(v));
function Gallery({ ids, t }) {
  const [big, setBig] = useState(null);
  return (
    <section className="ig-card ig-gal">
      <h3 className="ig-h">{t.gallery}</h3>
      <div className={'ig-gal__grid ig-gal__grid--' + Math.min(ids.length, 3)}>
        {ids.map((mid, i) => <button key={mid} type="button" className="ig-gal__i" onClick={() => setBig(i)} aria-label={t.gallery + ' ' + (i + 1)}><img src={'/api/t?a=m&mid=' + mid} alt="" loading="lazy" /></button>)}
      </div>
      {big !== null && (
        <div className="ig-lightbox" role="dialog" aria-modal="true" onClick={() => setBig(null)}>
          <img src={'/api/t?a=m&mid=' + ids[big]} alt="" />
          {ids.length > 1 && <div className="ig-gal__nav" onClick={(e) => e.stopPropagation()}><button type="button" aria-label="‹" onClick={() => setBig((big - 1 + ids.length) % ids.length)}>‹</button><span>{big + 1} / {ids.length}</span><button type="button" aria-label="›" onClick={() => setBig((big + 1) % ids.length)}>›</button></div>}
        </div>
      )}
    </section>
  );
}

function hijriOf(iso, lang) {
  try {
    const [y, m, d] = iso.split('-').map(Number);
    return new Intl.DateTimeFormat(lang === 'en' ? 'en-u-ca-islamic-umalqura' : 'ar-SA-u-ca-islamic-umalqura-nu-arab', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(Date.UTC(y, m - 1, d, 12)));
  } catch (e) { return ''; }
}
// v: the page's voice; the calendar entry is named in Arabic (Gulf words on a Gulf page)
function icsUrl(d, id, v) {
  const day = (d.date || '').replace(/-/g, '');
  const t = (d.time || '20:00').replace(':', '') + '00';
  const body = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Talla//AR', 'BEGIN:VEVENT', `UID:${id || 'talla'}@talla`, `SEQUENCE:${(d.news && d.news.n) || 0}`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`,
    `DTSTART:${day}T${t}`, 'DURATION:PT4H', `SUMMARY:${titleOf(d, v === 'gulf' ? 'gulf' : 'ar')}`, `LOCATION:${[d.venue, d.address].filter(Boolean).join('، ')}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
  return URL.createObjectURL(new Blob([body], { type: 'text/calendar' }));
}
function gcalUrl(d, v) {
  const day = (d.date || '').replace(/-/g, '');
  const [h, mi] = (d.time || '20:00').split(':').map(Number);
  const pad = (n) => String(n).padStart(2, '0');
  const end = `${pad(Math.min(23, h + 4))}${pad(mi)}00`;
  return `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(titleOf(d, v === 'gulf' ? 'gulf' : 'ar'))}&dates=${day}T${pad(h)}${pad(mi)}00/${day}T${end}&location=${encodeURIComponent([d.venue, d.address].filter(Boolean).join('، '))}`;
}
const waNum = (p) => { let x = (p || '').replace(/[^\d+]/g, ''); if (x.startsWith('+')) x = x.slice(1); if (x.startsWith('00')) x = x.slice(2); if (x.startsWith('0')) x = '20' + x.slice(1); return x; };

function Countdown({ d, t, lang }) {
  const now = useNow(1000);
  const target = new Date(`${d.date}T${d.time || '20:00'}:00`).getTime();
  let diff = Math.max(0, target - now);
  const parts = [864e5, 36e5, 6e4, 1e3].map((u) => { const v = Math.floor(diff / u); diff -= v * u; return v; });
  const labels = [t.days, t.hours, t.mins, t.secs];
  return (
    <section className="ig-card" aria-label={t.until}>
      <p className="ig-kicker">{t.until}</p>
      <div className="ig-count">{parts.map((v, i) => <div key={i}><b>{num(String(v).padStart(i ? 2 : 1, '0'), lang)}</b><span>{labels[i]}</span></div>)}</div>
      <p className="ig-when" style={{ marginBottom: 0 }}>{t.date(d.date)}{d.hijri !== false && hijriOf(d.date, lang) ? <><br /><span className="ig-dim">{hijriOf(d.date, lang)}</span></> : null}</p>
    </section>
  );
}

// once the event is over the countdown gives way to a thank-you, with a way into the album
function AfterParty({ d, t }) {
  const album = d.album !== false;
  return (
    <section className="ig-card ig-after" aria-label={t.afterK}>
      <p className="ig-kicker">{t.afterK}</p>
      <h3 className="ig-h">{t.afterH}</h3>
      <p className="ig-dim">{album ? t.afterP : t.afterP2}</p>
      {album && <a className="ig-btn" href="#album" onClick={(e) => { const el = document.getElementById('album'); if (el) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth', block: 'start' }); } }}><Icon n="photo" size={18} />{t.afterBtn}</a>}
    </section>
  );
}

// the live stream for guests who can't make it: "live now" from half an hour before the start until the event is over,
// then the recording for platforms that keep one
function LiveStream({ d, t, lang, demo }) {
  const now = useNow(30000);
  const [note, setNote] = useState(false);
  const start = new Date(`${d.date}T${d.time || '20:00'}:00`).getTime();
  const phase = eventOver(d, now) ? 'after' : !Number.isNaN(start) && now >= start - 30 * 6e4 ? 'now' : 'soon';
  const where = platformOf(d.stream, lang);
  if (phase === 'after' && !['YouTube', 'Facebook'].includes(platformOf(d.stream, 'en'))) return null;
  const label = phase === 'after' ? t.liveAfterBtn : where ? t.liveOn(where) : t.liveWatch;
  return (
    <section className={'ig-card ig-live' + (phase === 'now' ? ' is-on' : '')} id="live" aria-label={t.liveH}>
      {phase === 'now' ? <p className="ig-kicker ig-live__on"><span className="ig-live__dot" aria-hidden="true" />{t.liveNow}</p> : <p className="ig-kicker">{phase === 'after' ? t.liveAfterK : t.liveK}</p>}
      <h3 className="ig-h">{phase === 'now' ? t.liveNowH : phase === 'after' ? t.liveAfterH : t.liveH}</h3>
      {phase === 'soon' && d.date && <p className="ig-dim">{t.liveSoon} {t.date(d.date)}{d.time ? (lang === 'en' ? ' at ' : '، ') + t.time(d.time) : ''}</p>}
      <a className={'ig-btn' + (phase === 'soon' ? ' ig-btn--ghost' : '')} href={demo ? '#live' : d.stream} target={demo ? undefined : '_blank'} rel="noopener noreferrer" onClick={demo ? (e) => { e.preventDefault(); setNote(true); } : undefined}><Icon n="video" size={18} />{label}</a>
      {note && <p className="ig-small" role="status">{t.liveDemo}</p>}
    </section>
  );
}

// «ألوان الحفلة»: the colours the hosts ask guests to wear, as round swatches with their names, and the ones nobody should
// wear crossed out; in the invitation's voice (Egyptian, Gulf, English). Small, inline, in the assistant's answer.
function Colors({ cols, voice, small }) {
  const W = COLOR_WORDS[voice] || COLOR_WORDS.eg;
  return (
    <div className={'ig-cols' + (small ? ' ig-cols--sm' : '')}>
      {[['wear', W.wear], ['avoid', W.avoid]].filter(([k]) => cols[k].length > 0).map(([k, label]) => (
        <div className={'ig-cols__g ig-cols__g--' + k} key={k}>
          <p className="ig-cols__k">{small ? label + ':' : label}</p>
          <ul className="ig-cols__list" aria-label={label}>
            {cols[k].map((x) => <li key={x.c}><i className={'ig-sw' + (k === 'avoid' ? ' ig-sw--no' : '')} style={{ background: x.c }} aria-hidden="true" /><span dir="auto">{colorName(x, voice)}</span></li>)}
          </ul>
        </div>
      ))}
    </div>
  );
}

// «جايين من بعيد؟»: the places the hosts suggest to guests from out of town, each with its link (named for what it opens),
// a call and, for a mobile, WhatsApp; then the note on getting there (the bus, parking, the nearest station)
function linkKind(u) {
  let h = ''; let p = '';
  try { const x = new URL(u); h = x.hostname.toLowerCase().replace(/^www\./, ''); p = x.pathname.toLowerCase(); } catch (e) { return 'web'; }
  if (/^(maps\.app\.goo\.gl|maps\.google\.[a-z.]+|maps\.apple\.com|(ul\.)?waze\.com)$/.test(h) || (/^(goo\.gl|google\.[a-z.]+)$/.test(h) && p.startsWith('/maps'))) return 'map';
  return /(^|\.)(booking\.com|airbnb\.[a-z.]+|agoda\.com|expedia\.[a-z.]+|hotels\.com|trip\.com|almosafer\.com|gathern\.co|vrbo\.com)$/.test(h) ? 'book' : 'web';
}
function FarCard({ far, t }) {
  const go = { map: [t.farMap, 'pin'], book: [t.farBook, 'cal'], web: [t.farWeb, 'globe'] };
  return (
    <section className="ig-card ig-far" id="stay" aria-label={t.farH}>
      <h3 className="ig-h">{t.farH}</h3>
      {far.stay.length > 0 && <p className="ig-far__k"><Icon n="bed" size={17} />{t.farStay}</p>}
      {far.stay.length > 0 && (
        <ul className="ig-far__list">
          {far.stay.map((p, i) => {
            const tel = telOf(p.phone);
            const wa = waMobile(p.phone);
            const [label, ic] = go[linkKind(p.link)];
            return (
              <li key={i}>
                <b className="ig-far__n" dir="auto">{p.name}</b>
                {p.note && <p className="ig-far__note" dir="auto">{p.note}</p>}
                {(p.link || tel) && (
                  <div className="ig-far__btns">
                    {p.link && <a className="ig-btn ig-btn--sm" href={p.link} target="_blank" rel="noopener noreferrer nofollow"><Icon n={ic} size={16} />{label}</a>}
                    {tel && <a className="ig-btn ig-btn--ghost ig-btn--sm" href={'tel:' + tel} title={tel} aria-label={`${t.farCall} ${tel}`}><Icon n="phone" size={16} />{t.farCall}</a>}
                    {wa && <a className="ig-btn ig-btn--ghost ig-btn--sm" href={'https://wa.me/' + wa} target="_blank" rel="noopener"><Icon n="chat" size={16} />{t.farWa}</a>}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {far.ride && (
        <div className="ig-far__ride">
          <p className="ig-far__k"><Icon n="bus" size={17} />{t.farRide}</p>
          <p className="ig-far__txt" dir="auto">{far.ride}</p>
        </div>
      )}
    </section>
  );
}

function EntryPass({ url, guest, t, lang, count }) {
  const { d, size } = useMemo(() => qrPath(url), [url]);
  return (
    <section className="ig-card ig-pass" id="pass" aria-label={t.pass}>
      <p className="ig-kicker">{t.pass}</p>
      <h3 className="ig-h" style={{ marginBottom: 6 }}>{guest.n}</h3>
      <p className="ig-dim" style={{ margin: '0 0 14px' }}>{count > 1 ? t.seatsN(count) : ''}{guest.t ? `${count > 1 ? '، ' : ''}${t.table} ${num(guest.t, lang)}` : ''}</p>
      <svg viewBox={`0 0 ${size} ${size}`} className="ig-qr" shapeRendering="crispEdges" role="img" aria-label="QR"><path d={d} fill="#140A33" /></svg>
      <p className="ig-small">{t.passNote}</p>
    </section>
  );
}

/* the hosts' own questions, answered along with the reply: tap a choice (again to undo it) or write a line */
function HostAsks({ asks, ans, setAns, t }) {
  return asks.map((a) => (a.o.length ? (
    <fieldset className="ig-hask" key={a.id}>
      <legend>{a.q}</legend>
      <div className="ig-hask__o">{a.o.map((o) => { const on = ans[a.id] === o; return <button key={o} type="button" className={'ig-chip' + (on ? ' on' : '')} aria-pressed={on} onClick={() => setAns({ ...ans, [a.id]: on ? '' : o })}>{o}</button>; })}</div>
    </fieldset>
  ) : (
    <label className="ig-field ig-hask__w" key={a.id}>{a.q}<input value={ans[a.id] || ''} maxLength={160} placeholder={t.askPh2} onChange={(e) => setAns({ ...ans, [a.id]: e.target.value })} /></label>
  )));
}

// what this guest has already said: from the server for a personal link (a family may share one phone), from this phone otherwise
const replyOf = ({ mine, guest, sid, mode }) => (mine ? { name: mine.n || (guest && guest.n) || '', status: mine.s, count: mine.c || 1, note: mine.note || '', ans: mine.a || {}, at: mine.at || 0 } : guest && mode === 'live' ? null : getMyRsvp(sid || 'demo'));
// a reply from before the last change of plans was to the old date or place
const beforeNews = (reply, d) => { const n = newsOf(d); return !!(n && n.k === 'moved' && reply && (reply.at || 0) < n.at); };
// r = { name, status, count, note, ans }. If the plan has changed since this page was opened, the page is loaded again first.
async function sendReply({ d, sid, guest, mode }, r) {
  if (mode === 'live') await api('rsvp', { body: { id: sid, gid: guest ? guest.gid : '', name: r.name, s: r.status, c: r.count, note: r.note, a: r.ans, v: d.news ? d.news.at : 0 } });
  const kept = { ...r, at: Math.max(Date.now(), d.news ? d.news.at + 1 : 0) };
  saveMyRsvp(sid || 'demo', kept);
  return kept;
}
const planChanged = (e) => !!e && e.status === 409 && e.message === 'news';
const reloadNews = () => setTimeout(() => { location.hash = '#news'; location.reload(); }, 1400);

/* a change of plans, first thing after the cover: the old plan struck out, the new one, and one tap to confirm again */
function NewsCard({ ctx, t, lang }) {
  const { d, raw, guest, reply, setReply, over } = ctx;
  const n = newsOf(d);
  const [busy, setBusy] = useState('');
  const [msg, setMsg] = useState('');
  const [ok, setOk] = useState(false);
  if (!n || n.k === 'off' || over) return null;
  const who = guest ? { party: guest.p } : null;
  const head = newsHead(raw, who, t.v);
  if (n.k === 'wait') {
    return (
      <section className="ig-card ig-news" id="news" aria-label={head}>
        <p className="ig-kicker">{t.newsK}</p>
        <h3 className="ig-h">{head}</h3>
        {n.was && n.was.date && <p className="ig-news__r"><Icon n="cal" size={18} /><span><s>{t.date(n.was.date)}</s></span></p>}
        {n.note && <p className="ig-quote">{n.note}</p>}
        <p className="ig-dim">{t.newsWait}</p>
      </section>
    );
  }
  const moves = movesOf(raw, who);
  const timed = moves.some((m) => m.day || m.hour || m.set);
  const old = beforeNews(reply, d);
  const again = async (status) => {
    setBusy(status); setMsg('');
    try { setReply(await sendReply(ctx, { ...reply, name: reply.name || (guest ? guest.n : ''), status, count: status === 'yes' ? Math.max(1, reply.count || 1) : 0 })); setOk(true); } catch (e) { if (planChanged(e)) { setMsg(t.newsReload); reloadNews(); } else setMsg(errText(e)); }
    setBusy('');
  };
  const toForm = () => { ctx.openForm(); setTimeout(() => { const el = document.getElementById('rsvp'); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 60); };
  return (
    <section className="ig-card ig-news" id="news" aria-label={head}>
      <p className="ig-kicker">{t.newsK}</p>
      <h3 className="ig-h">{head}</h3>
      {moves.map((m, i) => (
        <div className="ig-news__m" key={i}>
          {m.label && <b className="ig-news__l">{m.label}</b>}
          {(m.day || m.hour || m.set) && <p className="ig-news__r"><Icon n="cal" size={18} /><span>{(m.day || m.hour) && m.was.date && <s>{dateOf(m.was, lang, t.v === 'gulf')}</s>}<b>{dateOf(m.now, lang, t.v === 'gulf')}</b></span></p>}
          {m.place && <p className="ig-news__r"><Icon n="pin" size={18} /><span>{placeOf(m.was, lang) && <s>{placeOf(m.was, lang)}</s>}<b>{placeOf(m.now, lang)}</b></span></p>}
        </div>
      ))}
      {n.note && <p className="ig-quote">{n.note}</p>}
      {old && reply.status !== 'no' && (
        <div className="ig-news__q">
          <p>{t.newsAsk}</p>
          <div className="ig-row">
            <button type="button" className="ig-btn" disabled={!!busy} onClick={() => again('yes')}><Icon n="check" size={18} sw={2.6} />{busy === 'yes' ? t.sending : t.newsYes}</button>
            <button type="button" className="ig-btn ig-btn--ghost" disabled={!!busy} onClick={() => again('no')}>{busy === 'no' ? t.sending : t.newsNo}</button>
          </div>
          <button type="button" className="ig-link" onClick={toForm}>{t.newsEdit}</button>
        </div>
      )}
      {old && reply.status === 'no' && <div className="ig-news__q"><p>{t.newsWasNo}</p><button type="button" className="ig-btn ig-btn--sm" onClick={toForm}>{t.newsEdit}</button></div>}
      {ok && !old && <p className="ig-news__ok" role="status"><Icon n="check" size={18} sw={2.6} />{timed ? t.newsOk : t.newsOkP}</p>}
      {msg && <p className="ig-err" role="alert">{msg}</p>}
      {timed && <a className="ig-btn ig-btn--ghost ig-btn--sm ig-news__cal" href={gcalUrl(d, t.v)} target="_blank" rel="noopener"><Icon n="cal" size={16} />{t.newsCal}</a>}
    </section>
  );
}

/* a cancelled event: a quiet page with the hosts' words, no music, no reply form */
function Cancelled({ ctx, t, lang, setLang }) {
  const { d } = ctx;
  const design = designById(d.design);
  const n = newsOf(d);
  return (
    <div className={'ig ig-offp ' + (design.tone === 'light' ? 'ig--light' : 'ig--dark')} style={{ '--bg': design.base, '--ink': design.ink }} dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang}>
      <div className="ig-backdrop" style={{ backgroundImage: `url(${artOf(design, true)})` }} aria-hidden="true" />
      {d.lang === 'both' && <div className="ig-tools"><button type="button" className="ig-pill" onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')}>{lang === 'ar' ? 'English' : 'عربي'}</button></div>}
      <div className="ig-offp__in">
        <section className="ig-card" id="news">
          <p className="ig-kicker">{titleOf(d, t.v)}</p>
          <h1 className="ig-h">{newsHead(ctx.raw, null, t.v)}</h1>
          {n.was && n.was.date && <p className="ig-news__r"><Icon n="cal" size={18} /><span><s>{t.date(n.was.date)}</s></span></p>}
          <p className="ig-offp__t">{t.newsOff}</p>
          {n.note && <p className="ig-quote">{n.note}</p>}
          {d.contact && <a className="ig-btn ig-btn--ghost" href={`https://wa.me/${waNum(d.contact)}`} target="_blank" rel="noopener"><Icon n="chat" size={18} />{t.newsTalk}</a>}
        </section>
      </div>
    </div>
  );
}

function Rsvp({ ctx, t, lang }) {
  const { d, sid, guest, mode, reply: first, setReply } = ctx;
  const asks = asksOf(d);
  // «جاوب على الأسئلة» from WhatsApp (#rsvp) opens the form straight on the questions
  const [saved, setSaved] = useState(first && !(location.hash === '#rsvp' && unanswered(asks, first.status, first.ans, true).length) ? first : null);
  const [ans, setAns] = useState((first && first.ans) || {});
  const [name, setName] = useState((first && first.name) || (guest && guest.n) || '');
  const [st, setSt] = useState((first && first.status) || 'yes');
  const max = guest && guest.m ? guest.m : 12;
  const [count, setCount] = useState(Math.min(max, (first && first.count) || 1));
  const [note, setNote] = useState((first && first.note) || '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  // answered from the change-of-plans card, or asked from there to open the form
  const known = useRef(first && first.at);
  useEffect(() => { if (first && first.at !== known.current) { known.current = first.at; setSaved(first); setSt(first.status); if (first.count) setCount(Math.min(max, first.count)); } }, [first && first.at]);
  useEffect(() => { if (ctx.formN) setSaved(null); }, [ctx.formN]);
  const submit = async (e) => {
    e.preventDefault();
    const said = {};
    if (st !== 'no') for (const a of asks) { const v = String(ans[a.id] || '').trim(); if (v && (!a.o.length || a.o.includes(v))) said[a.id] = v; }
    const r = { name: name.trim(), status: st, count: st === 'yes' ? count : 0, note, ans: said };
    if (!r.name) return;
    setBusy(true); setErr('');
    try {
      const kept = await sendReply(ctx, r);
      setReply(kept); setSaved(kept);
    } catch (e2) { if (planChanged(e2)) { setErr(t.newsReload); reloadNews(); } else setErr(errText(e2)); }
    setBusy(false);
  };
  const left = saved ? unanswered(asks, saved.status, saved.ans, true) : [];
  if (saved) {
    return (
      <>
        <section className="ig-card ig-thanks" role="status" id="rsvp-done">
          <span className="ig-check"><Icon n="check" size={30} sw={2.6} /></span>
          <h3>{beforeNews(saved, d) ? t.newsOld : t.thanks}</h3>
          <p>{saved.status === 'yes' ? t.seeYou(saved.count) : saved.status === 'maybe' ? t.maybeT : t.noT}</p>
          {asks.some((a) => (saved.ans || {})[a.id]) && <ul className="ig-hask__said">{asks.filter((a) => (saved.ans || {})[a.id]).map((a) => <li key={a.id}><span>{a.q}</span> <b>{saved.ans[a.id]}</b></li>)}</ul>}
          {left.length > 0 && <div className="ig-hask__left"><p>{t.askLeft(left.length)}</p><button type="button" className="ig-btn ig-btn--sm" onClick={() => setSaved(null)}>{t.askGo}</button></div>}
          {saved.status === 'no' && streamOk(d.stream) && <a className="ig-btn ig-btn--ghost ig-live__go" href="#live" onClick={(e) => { const el = document.getElementById('live'); if (el) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); } }}><Icon n="video" size={18} />{t.liveNo}</a>}
          <button type="button" className="ig-link" onClick={() => setSaved(null)}>{t.change}</button>
        </section>
        {saved.status === 'yes' && guest && mode === 'live' && <EntryPass url={`${location.origin}/q/${sid}/${guest.gid}`} guest={guest} t={t} lang={lang} count={saved.count} />}
      </>
    );
  }
  return (
    <form className="ig-card ig-form" onSubmit={submit} id="rsvp">
      <h3 className="ig-h">{t.rsvp}</h3>
      {d.rsvpBy && <p className="ig-dim" style={{ marginTop: -6 }}>{t.rsvpBy} {t.date(d.rsvpBy)}</p>}
      {!guest && <label className="ig-field">{t.name}<input required value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" /></label>}
      <div className="ig-opts" role="radiogroup" aria-label={t.rsvp}>
        {[['yes', t.yes], ['maybe', t.maybe], ['no', t.no]].map(([k, l]) => (
          <button type="button" key={k} role="radio" aria-checked={st === k} className={'ig-opt' + (st === k ? ' on' : '')} onClick={() => setSt(k)}>
            <span>{l}</span>{st === k && <Icon n="check" size={18} sw={2.6} />}
          </button>
        ))}
      </div>
      {st === 'yes' && max > 1 && (
        <div className="ig-step"><span>{t.with}</span>
          <div><button type="button" aria-label={t.fewer} onClick={() => setCount(Math.max(1, count - 1))}>−</button><b>{num(count, lang)}</b><button type="button" aria-label={t.more1} onClick={() => setCount(Math.min(max, count + 1))}>+</button></div>
        </div>
      )}
      {st !== 'no' && asks.length > 0 && <HostAsks asks={asks} ans={ans} setAns={setAns} t={t} />}
      <label className="ig-field">{t.note}<textarea rows="3" value={note} onChange={(e) => setNote(e.target.value)} maxLength={400} /></label>
      {err && <p className="ig-err" role="alert">{err}</p>}
      <button className="ig-btn" type="submit" disabled={busy}>{busy ? t.sending : t.send}</button>
      <p className="ig-small">{t.rsvpNote}</p>
    </form>
  );
}

function Gifts({ ctx, t, lang }) {
  const { d, sid, guest, mode } = ctx;
  const [taken, setTaken] = useState(ctx.gifts || {});
  const [mineG, setMineG] = useState(() => ls.read('talla.gift.' + (sid || 'demo'), []));
  // the token that lets this browser take its own reservation back (only reservations made here have one)
  const [keys, setKeys] = useState(() => ls.read('talla.giftk.' + (sid || 'demo'), {}));
  const [busy, setBusy] = useState('');
  const [msg, setMsg] = useState('');
  const list = d.gifts || [];
  if (!list.length && !d.cash) return null;
  const keep = (m, ks) => { setMineG(m); ls.write('talla.gift.' + (sid || 'demo'), m); setKeys(ks); ls.write('talla.giftk.' + (sid || 'demo'), ks); };
  const reserve = async (g) => {
    let name = guest ? guest.n : (getMyRsvp(sid || 'demo') || {}).name;
    if (!name) { name = window.prompt(t.yourName) || ''; if (!name.trim()) return; }
    setBusy(g.id); setMsg('');
    try {
      let k = 'demo';
      if (mode === 'live') { const r = await api('gift', { body: { id: sid, gift: g.id, name, gid: guest ? guest.gid : '' } }); if (r.taken) { setTaken({ ...taken, [g.id]: true }); setMsg(t.takenNow); setBusy(''); return; } k = r.k || ''; }
      keep([...mineG, g.id], k ? { ...keys, [g.id]: k } : keys); setTaken({ ...taken, [g.id]: true });
    } catch (e) { setMsg(errText(e)); }
    setBusy('');
  };
  const undo = async (g) => {
    if (!window.confirm(t.giftUndoQ(g.name))) return;
    setBusy(g.id); setMsg('');
    try {
      if (mode === 'live') await api('giftoff', { body: { id: sid, gift: g.id, k: keys[g.id] } });
      const ks = { ...keys }; delete ks[g.id];
      keep(mineG.filter((x) => x !== g.id), ks);
      const tk = { ...taken }; delete tk[g.id]; setTaken(tk);
      setMsg(t.giftUndone);
    } catch (e) { setMsg(errText(e)); }
    setBusy('');
  };
  return (
    <section className="ig-card" aria-label={t.gifts}>
      <h3 className="ig-h">{t.gifts}</h3>
      {list.length > 0 && <p className="ig-dim" style={{ marginTop: -4 }}>{t.giftsNote}</p>}
      <ul className="ig-gifts">
        {list.map((g) => {
          const mine = mineG.includes(g.id); const tk = taken[g.id];
          return (
            <li key={g.id}>
              <span><Icon n="gift" size={20} /><b>{g.name}</b>{g.link && <a href={g.link} target="_blank" rel="noopener nofollow" className="ig-link">{t.seeIt}</a>}</span>
              {mine ? <span className="ig-gift__mine"><em className="ig-tag ig-tag--mine">{t.yours}</em>{keys[g.id] && <button type="button" className="ig-link" disabled={busy === g.id} onClick={() => undo(g)}>{t.giftUndo}</button>}</span> : tk ? <em className="ig-tag">{t.reserved}</em> : <button type="button" className="ig-btn ig-btn--sm" disabled={busy === g.id} onClick={() => reserve(g)}>{t.reserve}</button>}
            </li>
          );
        })}
      </ul>
      {msg && <p className="ig-err" role="status">{msg}</p>}
      {d.cash && <CashGift text={d.cash} t={t} />}
    </section>
  );
}
function CashGift({ text, t }) {
  const [ok, setOk] = useState(false);
  return (
    <div className="ig-cash">
      <p className="ig-kicker" style={{ margin: 0 }}>{t.cash}</p>
      <p style={{ margin: '6px 0 10px', fontWeight: 700, direction: 'ltr', unicodeBidi: 'plaintext' }}>{text}</p>
      <button type="button" className="ig-btn ig-btn--ghost ig-btn--sm" onClick={async () => { await copyText(text); setOk(true); setTimeout(() => setOk(false), 1600); }}><Icon n="copy" size={16} />{ok ? t.copied : t.copy}</button>
    </div>
  );
}

const norm = (s) => String(s || '').toLowerCase().replace(/[أإآا]/g, 'ا').replace(/[ىي]/g, 'ي').replace(/ة/g, 'ه').replace(/[؟?!.,،]/g, ' ');
// each group ends with the Gulf words for it («فيه مواقف؟»، «البزران معزومين؟»، «متى يبدأ؟»، «وين القاعة؟»)
const SYN = [['ركن', 'نركن', 'اركن', 'باركنج', 'باركينج', 'جراج', 'عربيه', 'عربيات', 'العربيات', 'parking', 'car', 'مواقف', 'موقف', 'سياره', 'سيارات', 'سيارتي', 'valet'], ['اطفال', 'الاطفال', 'ولاد', 'عيال', 'kids', 'children', 'بزران', 'يهال', 'ورعان', 'صغار'], ['لبس', 'البس', 'دريس', 'سواريه', 'كود', 'dress', 'الزي', 'رسمي', 'ثوب', 'بشت', 'عبايه'], ['ساعه', 'امتي', 'ميعاد', 'الدخول', 'بيبدا', 'time', 'متي', 'موعد', 'وقت', 'يبدا'], ['فين', 'مكان', 'عنوان', 'اوصل', 'لوكيشن', 'خريطه', 'where', 'location', 'وين', 'موقع'], ['هديه', 'هدايا', 'gift']];
const expand = (w) => { const g = SYN.find((x) => x.some((y) => w.includes(y) || y.includes(w))); return g ? g : [w]; };
// two more groups for guests from out of town: where to stay, and getting there. Stricter than SYN: a word counts once it
// loses a leading و ف ب ل ك ه or ال / لل (هنبات، بالفندق، للمطار); a stem ending in $ is the whole word (نبات, not نباتي;
// bus, not business) and one starting with ال keeps it (القطر is the train, قطر is Qatar)
const STAY_W = ['فندق', 'فنادق', 'اوتيل', 'هوتيل', 'لوكاند', 'مبيت', 'بيات$', 'نبات$', 'نبيت', 'ننام', 'نسكن', 'السكن', 'اقام', 'شاليه', 'شقق', 'شقه$', 'منتجع',
  'hotel', 'motel', 'hostel', 'stay', 'sleep', 'accommodation', 'lodg', 'resort', 'airbnb', 'chalet'];
const RIDE_W = ['مواصل', 'اوتوبيس', 'اتوبيس', 'باص', 'شاتل', 'توصيل', 'نوصل', 'محطه', 'محطات', 'القطر', 'قطار', 'مطار', 'طياره', 'طيران', 'تاكسي', 'اوبر$', 'ميكروباص', 'مترو', 'لنش', 'مركب',
  'transport', 'shuttle', 'bus$', 'buses', 'coach', 'train', 'station', 'airport', 'flight', 'fly', 'taxi', 'uber', 'careem', 'pickup', 'transfer', 'metro', 'ferry', 'boat', 'driv'];
const RIDE_ASK = /(^| )(get|getting) (there|to)( |$)|ازاي (نيجي|نروح)|(نيجي|نروح) ازاي|كيف (نجي|نروح)/;
const unPrefix = (w) => w.replace(/^(?:[وفبكه]?(?:ال|لل)|[وفبلكه])/, '');
const hits = (w, stems) => stems.some((s) => {
  const whole = s.endsWith('$');
  const k = whole ? s.slice(0, -1) : s;
  if (k.startsWith('ال')) return w === k || w.replace(/^[وفب]/, '') === k;
  return [w, unPrefix(w)].some((x) => (whole ? x === k : x.startsWith(k)));
});
const topicOf = (w) => (hits(w, STAY_W) ? 'stay' : hits(w, RIDE_W) ? 'ride' : '');
// what to wear, and which colour: the dress code's own words, and colour words (a colour named in the invitation too)
const DRESS_W = ['لبس', 'نلبس', 'يلبس', 'تلبس', 'البس', 'دريس', 'سواريه', 'فستان', 'فساتين', 'هدوم', 'ملابس', 'dress', 'wear', 'outfit', 'attire', 'الزي', 'ثوب', 'بشت', 'عبايه'];
const COLOR_W = ['لون', 'الوان', 'الالوان', 'ابيض$', 'اسود$', 'colour', 'color', 'white$', 'black$'];
const aboutDress = (f) => norm(f.q + ' ' + f.a).split(/\s+/).some((w) => hits(w, DRESS_W) || hits(w, COLOR_W));
function Faq({ d, t, far, farShown, cols, voice }) {
  const list = d.faq || [];
  const [open, setOpen] = useState(null);
  const [q, setQ] = useState('');
  const [ans, setAns] = useState(null);
  if (!list.length && !far) return null;
  // the colours go with any answer about what to wear
  const withCols = (i) => !!cols && i !== null && i !== undefined && i >= 0 && aboutDress(list[i]);
  const ask = (e) => {
    e.preventDefault();
    const nq = norm(q);
    const all = nq.split(/\s+/).filter(Boolean);
    // where to stay, or getting there: answered from «جايين من بعيد؟» when the hosts filled it in
    const stay = !!far && far.stay.length > 0 && all.some((w) => hits(w, STAY_W));
    const ride = !!far && !!far.ride && (all.some((w) => hits(w, RIDE_W)) || RIDE_ASK.test(nq));
    if (stay || ride) { setAns({ stay, ride }); return; }
    // a colour («ألبس أبيض؟», «الألوان إيه؟»): the party's colours, with the hosts' own dress code answer if there is one
    const named = cols ? [...cols.wear, ...cols.avoid].flatMap((x) => ['eg', 'gulf', 'en'].map((v) => norm(colorName(x, v)).split(/\s+/)[0] + '$')) : [];
    if (cols && all.some((w) => hits(w, COLOR_W) || hits(w, named))) { const i = list.findIndex(aboutDress); setAns({ dress: true, i: i >= 0 ? i : null }); return; }
    const words = all.filter((w) => w.length > 2);
    let best = null; let score = 0;
    list.forEach((f, i) => {
      const hay = norm(f.q + ' ' + f.a);
      const tops = new Set(hay.split(/\s+/).map(topicOf).filter(Boolean));
      const s = words.filter((w) => expand(w).some((x) => hay.includes(x)) || hay.includes(w.slice(0, -1)) || tops.has(topicOf(w))).length;
      if (s > score) { score = s; best = i; }
    });
    if (best !== null) setAns({ i: best });
    // what to wear, with no answer of the hosts' own: the dress code and the colours from the invitation
    else if ((d.dress || cols) && all.some((w) => hits(w, DRESS_W))) setAns({ dress: true, i: null });
    // parking: no answer has it, but the note on getting there does
    else if (far && far.ride && words.some((w) => expand(w) === SYN[0]) && SYN[0].some((x) => norm(far.ride).includes(x))) setAns({ ride: true });
    else setAns({ none: true });
  };
  const toCard = (e) => { const el = document.getElementById('stay'); if (el) { e.preventDefault(); el.scrollIntoView({ behavior: 'smooth', block: 'start' }); } };
  return (
    <section className="ig-card ig-faq" aria-label={t.ask}>
      <h3 className="ig-h">{t.ask}</h3>
      {list.length > 0 && <div className="ig-chips">{list.map((f, i) => <button key={i} type="button" className={'ig-chip' + (open === i ? ' on' : '')} aria-expanded={open === i} onClick={() => { setOpen(open === i ? null : i); setAns(null); }}>{f.q}</button>)}</div>}
      {open !== null && (withCols(open) ? <div className="ig-bubble ig-bubble--dress" role="status"><p>{list[open].a}</p><Colors cols={cols} voice={voice} small /></div> : <p className="ig-bubble" role="status">{list[open].a}</p>)}
      <form className="ig-ask" onSubmit={ask}><input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.askPh} aria-label={t.askPh} /><button type="submit" className="ig-btn ig-btn--sm">{t.askBtn}</button></form>
      {ans && (ans.none ? <p className="ig-bubble" role="status">{t.noAns}{d.contact && <> <a className="ig-link" href={`https://wa.me/${waNum(d.contact)}?text=${encodeURIComponent(q)}`} target="_blank" rel="noopener">{t.askHost}</a></>}</p>
        : ans.stay || ans.ride ? (
          <div className="ig-bubble ig-bubble--far" role="status">
            {ans.stay && <><b>{t.farAskStay}</b><ul>{far.stay.map((p, i) => <li key={i}><b dir="auto">{p.name}</b>{p.note && <span dir="auto"> · {p.note}</span>}</li>)}</ul></>}
            {ans.ride && <><b>{t.farAskRide}</b><p dir="auto">{far.ride}</p></>}
            {ans.stay && farShown && <a className="ig-link" href="#stay" onClick={toCard}>{t.farSee}</a>}
          </div>
        ) : ans.dress ? (
          <div className="ig-bubble ig-bubble--dress" role="status">
            {ans.i !== null ? <p><b>{list[ans.i].q}</b><br />{list[ans.i].a}</p> : d.dress ? <p><b>{t.dress}:</b> {d.dress}</p> : null}
            {cols && <Colors cols={cols} voice={voice} small />}
          </div>
        ) : withCols(ans.i) ? (
          <div className="ig-bubble ig-bubble--dress" role="status"><p><b>{list[ans.i].q}</b><br />{list[ans.i].a}</p><Colors cols={cols} voice={voice} small /></div>
        ) : <p className="ig-bubble" role="status"><b>{list[ans.i].q}</b><br />{list[ans.i].a}</p>)}
    </section>
  );
}

function useAlbum(ctx) {
  const [items, setItems] = useState([]);
  const load = async () => { if (ctx.mode !== 'live') return; try { const r = await api('album', { q: { id: ctx.sid } }); setItems(r.items || []); } catch (e) { /* ignore */ } };
  useEffect(() => { load(); const iv = setInterval(load, 30000); return () => clearInterval(iv); }, [ctx.sid]);
  return [items, setItems, load];
}

function Wishes({ ctx, t, items, reload }) {
  const { sid, guest, mode } = ctx;
  const [name, setName] = useState(guest ? guest.n : '');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const wishes = items.filter((x) => x.k === 'w');
  const send = async (e) => {
    e.preventDefault();
    if (!text.trim() || !name.trim()) { setMsg(t.needName); return; }
    if (mode !== 'live') { setMsg(t.demoOnly); return; }
    setBusy(true); setMsg('');
    try { await api('media', { body: { id: sid, kind: 'w', text: text.trim(), by: name.trim() } }); setText(''); setMsg(t.wishSent); reload(); } catch (e2) { setMsg(errText(e2)); }
    setBusy(false);
  };
  const sample = mode !== 'live' ? t.samples : [];
  return (
    <section className="ig-card" aria-label={t.wishes}>
      <h3 className="ig-h">{t.wishes}</h3>
      <ul className="ig-wishes">{[...wishes, ...sample].slice(0, 30).map((w) => <li key={w.mid}><p>{w.text}</p><b>{w.by}</b></li>)}</ul>
      <form className="ig-form" onSubmit={send} style={{ marginTop: 12 }}>
        {!guest && <label className="ig-field">{t.yourName}<input value={name} onChange={(e) => setName(e.target.value)} /></label>}
        <label className="ig-field"><span className="sr">{t.wishPh}</span><textarea rows="2" value={text} placeholder={t.wishPh} onChange={(e) => setText(e.target.value)} maxLength={300} /></label>
        <button className="ig-btn ig-btn--ghost" type="submit" disabled={busy}>{busy ? t.sending : t.wishBtn}</button>
        {msg && <p className="ig-small" role="status">{msg}</p>}
      </form>
    </section>
  );
}

function Album({ ctx, t, items, setItems, reload }) {
  const { sid, guest, mode } = ctx;
  const [name, setName] = useState(guest ? guest.n : (getMyRsvp(sid || 'demo') || {}).name || '');
  const [busy, setBusy] = useState('');
  const [msg, setMsg] = useState('');
  const [rec, setRec] = useState(null);
  const [secs, setSecs] = useState(0);
  const [big, setBig] = useState(null);
  const [Frame, setFrame] = useState(null);
  const fileRef = useRef();
  const photos = items.filter((x) => x.k === 'p');
  // the photo frame's code (and the canvas drawing it shares with the story picture) loads only when a guest opens it
  const openFrame = async () => { try { const m = await import('./framekit.jsx'); setFrame(() => m.PhotoFrame); } catch (e) { setMsg(errText(e)); } };
  const sendFramed = mode === 'live' ? async (x) => { await api('media', { body: { id: sid, kind: 'p', ...x } }); if (!name.trim()) setName(x.by); reload(); } : null;
  const voices = items.filter((x) => x.k === 'v');
  const ready = () => { if (mode !== 'live') { setMsg(t.demoOnly); return false; } if (!name.trim()) { setMsg(t.needName); return false; } return true; };
  const upload = async (files) => {
    if (!ready() || !files.length) return;
    setBusy('p'); setMsg(t.uploading);
    let ok = 0;
    for (const f of Array.from(files).slice(0, 12)) {
      try { const s = await shrinkImage(f); await api('media', { body: { id: sid, kind: 'p', mime: s.mime, data: s.data, by: name.trim() } }); ok++; } catch (e) { setMsg(errText(e)); }
    }
    setBusy(''); if (ok) { setMsg(t.uploaded); reload(); }
  };
  const startRec = async () => {
    if (!ready()) return;
    if (!navigator.mediaDevices || !window.MediaRecorder) { setMsg(t.noRec); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = ['audio/mp4', 'audio/webm;codecs=opus', 'audio/webm'].find((m) => MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)) || '';
      const mr = new MediaRecorder(stream, mime ? { mimeType: mime, audioBitsPerSecond: 32000 } : undefined);
      const chunks = []; const started = Date.now();
      mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((x) => x.stop()); clearInterval(mr._iv); setRec(null);
        const blob = new Blob(chunks, { type: (mr.mimeType || 'audio/webm').split(';')[0] });
        setBusy('v'); setMsg(t.uploading);
        try { await api('media', { body: { id: sid, kind: 'v', mime: blob.type, data: await blobToB64(blob), by: name.trim(), dur: Math.round((Date.now() - started) / 1000) } }); setMsg(t.uploaded); reload(); } catch (e) { setMsg(errText(e)); }
        setBusy('');
      };
      mr.start(); setSecs(0);
      mr._iv = setInterval(() => { const s = Math.round((Date.now() - started) / 1000); setSecs(s); if (s >= 45) mr.stop(); }, 500);
      setRec(mr);
    } catch (e) { setMsg(t.mic); }
  };
  return (
    <section className="ig-card" aria-label={t.album} id="album">
      <h3 className="ig-h">{t.album}</h3>
      <p className="ig-dim" style={{ marginTop: -4 }}>{t.albumNote}</p>
      {!guest && <label className="ig-field">{t.yourName}<input value={name} onChange={(e) => setName(e.target.value)} /></label>}
      <div className="ig-row" style={{ marginTop: 10 }}>
        <button type="button" className="ig-btn" disabled={!!busy || !!rec} onClick={() => (mode === 'live' ? fileRef.current.click() : setMsg(t.demoOnly))}><Icon n="camera" size={18} />{busy === 'p' ? t.uploading : t.addPhotos}</button>
        {rec ? <button type="button" className="ig-btn ig-btn--rec" onClick={() => rec.stop()}><span className="ig-dot" />{t.stop} {num(secs, ctx.lang)}</button>
          : <button type="button" className="ig-btn ig-btn--ghost" disabled={!!busy} onClick={startRec}><Icon n="music" size={18} />{busy === 'v' ? t.uploading : t.record}</button>}
        <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={(e) => { upload(e.target.files); e.target.value = ''; }} />
      </div>
      <button type="button" className="ig-frame" onClick={openFrame}><Icon n="camera" size={20} /><span><b>{t.frameBtn(ctx.d.occ)}</b><small>{t.frameNote}</small></span></button>
      {Frame && <Frame inv={{ ...ctx.d, sid }} lang={ctx.lang} voice={t.v} onClose={() => setFrame(null)} upload={sendFramed} name={guest ? guest.n : ''} />}
      {msg && <p className="ig-small" role="status">{msg}</p>}
      {photos.length > 0 && <div className="ig-grid">{photos.slice(0, 60).map((p) => <button type="button" key={p.mid} onClick={() => setBig(p)} aria-label={p.by}><img src={`/api/t?a=m&mid=${p.mid}`} alt={p.by} loading="lazy" /></button>)}</div>}
      {voices.length > 0 && <ul className="ig-voices">{voices.slice(0, 30).map((v) => <li key={v.mid}><b>{v.by}</b><audio controls preload="none" src={`/api/t?a=m&mid=${v.mid}`} /></li>)}</ul>}
      {big && <div className="ig-lightbox" role="dialog" aria-modal="true" onClick={() => setBig(null)}><img src={`/api/t?a=m&mid=${big.mid}`} alt={big.by} /><p>{big.by}</p></div>}
    </section>
  );
}

function Status({ kind, design, t }) {
  const d = designById(design || 'velvet');
  return (
    <div className="ig ig--dark" style={{ '--bg': d.base }}>
      <div className="ig-backdrop" style={{ backgroundImage: `url(${artOf(d, true)})` }} aria-hidden="true" />
      <div className="ig-col" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
        <div className="ig-card" style={{ maxWidth: 420 }}>
          <Mark size={46} />
          <h1 className="ig-h" style={{ marginTop: 12 }}>{kind === 'missing' ? t.missingT : t.pendingT}</h1>
          <p className="ig-dim">{kind === 'missing' ? t.missingS : t.pendingS}</p>
          <a className="ig-btn ig-btn--ghost" href="/">{t.made}</a>
        </div>
      </div>
    </div>
  );
}

function App() {
  const [ctx, setCtx] = useState(null);
  const [status, setStatus] = useState(null);
  const [opened, setOpened] = useState(false);
  const [lang, setLang] = useState('ar');
  const [playing, setPlaying] = useState(false);
  const audio = useRef();
  const fadeT = useRef();

  useEffect(() => {
    initPixels();
    try { if (window.self !== window.top) document.body.classList.add('embedded'); } catch (e) { document.body.classList.add('embedded'); }
    (async () => {
      const q = new URLSearchParams(location.search);
      const m = location.pathname.match(/^\/i\/([a-z0-9]{4,16})/);
      let c;
      if (m) {
        const sid = m[1];
        try {
          const r = await api('inv', { q: { id: sid, g: q.get('g'), s: q.get('s'), p: q.get('p') } });
          if (r.status !== 'live') { setStatus({ kind: 'pending', design: r.design }); return; }
          c = { mode: 'live', sid, d: { ...r.data, gallery: r.gallery || [] }, guest: r.guest, gifts: r.gifts || {}, mine: r.mine };
          if (r.news) c.d.news = r.news;
        } catch (e) { setStatus({ kind: e.status === 404 ? 'missing' : 'pending' }); return; }
      } else if (q.get('preview')) {
        const p = getPreview();
        c = p ? { mode: 'preview', d: { ...p, lang: p.lang || 'ar' } } : { mode: 'demo', d: demoContent(undefined, undefined, undefined, q.get('lang') === 'en' ? 'en' : 'ar', q.get('v') || undefined) };
      } else {
        c = { mode: 'demo', d: demoContent(q.get('demo') || 'velvet', q.get('occ') || 'wedding', q.get('music') || undefined, q.get('lang') === 'en' ? 'en' : 'ar', q.get('v') || undefined) };
        if (q.get('lang')) c.d.lang = q.get('lang');
        if (q.get('as')) c.guest = { n: q.get('as').slice(0, 40), gid: 'demo' };
        if (q.get('n1')) c.d.n1 = q.get('n1').slice(0, 28);
        if (q.get('n2')) c.d.n2 = q.get('n2').slice(0, 28);
      }
      const L = c.d.lang === 'en' ? 'en' : 'ar';
      setLang(q.get('lang') === 'en' && c.d.lang === 'both' ? 'en' : L);
      document.title = `${titleOf(c.d, pageVoice(c.d, 'ar'))} | طلّة`;
      if (c.mode === 'live' && ls.read('talla.opened.' + c.sid, false)) setOpened(true);
      if (c.d.opener === 'none') setOpened(true);                   // nothing to tap: the details are there from the start
      if (['#album', '#pass', '#rsvp', '#news'].includes(location.hash)) setOpened(true);
      c.raw = c.d;                                                  // before a split event is narrowed to this guest's party
      const sp = c.d.split;
      if (sp && c.guest && c.guest.p === 2) c.d = { ...c.d, date: sp.date || c.d.date, time: sp.time || c.d.time, venue: sp.venue, address: sp.address, map: sp.map, party: sp.l2 };
      else if (sp && c.guest && c.guest.p === 1) c.d = { ...c.d, party: sp.l1 };
      c.reply = replyOf(c);
      setCtx(c);
      track('view', { content_type: 'invitation', content_name: c.d.design });
    })();
  }, []);

  useEffect(() => {
    const onVis = () => { const a = audio.current; if (!a) return; if (document.hidden) a.pause(); else if (playing) a.play().catch(() => {}); };
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, [playing]);

  const startMusic = () => {
    const a = audio.current;
    if (!a || !a.src) return;
    a.volume = 0;
    const p = a.play();
    if (p && p.then) p.then(() => { setPlaying(true); let v = 0; clearInterval(fadeT.current); fadeT.current = setInterval(() => { v = Math.min(0.6, v + 0.04); a.volume = v; if (v >= 0.6) clearInterval(fadeT.current); }, 120); }).catch(() => setPlaying(false));
  };
  const toggleMusic = () => { const a = audio.current; if (!a) return; if (playing) { a.pause(); setPlaying(false); } else startMusic(); };
  useEffect(() => {
    if (!opened || !['#album', '#pass', '#rsvp', '#news'].includes(location.hash)) return undefined;
    // #pass (the reminder before the event) lands on the entry pass, or on the RSVP form if the guest hasn't replied;
    // #rsvp (the hosts' questions) lands on the form, or on the saved reply if there's nothing left to answer
    const by = (id) => document.getElementById(id);
    const tm = setTimeout(() => { const el = location.hash === '#pass' ? by('pass') || by('rsvp') : location.hash === '#rsvp' ? by('rsvp') || by('rsvp-done') : location.hash === '#news' ? by('news') : by('album'); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 450);
    return () => clearTimeout(tm);
  }, [opened, !!ctx]);

  if (status) return <Status kind={status.kind} design={status.design} t={status.design && GULF_ST.includes(styleOf(designById(status.design))) ? T.gulf : T.ar} />;
  if (!ctx) return <div className="ig-load"><Mark size={46} /></div>;
  const { d, mode, guest, sid } = ctx;
  const t = T[pageVoice(d, lang)];
  const design = designById(d.design);
  const news = newsOf(d);
  const hold = onHold(d);
  if (news && news.k === 'off') return <Cancelled ctx={ctx} t={t} lang={lang} setLang={setLang} />;
  if (!hold && new URLSearchParams(location.search).get('std') === '1') {
    return (
      <div className={'ig ig-std ' + (design.tone === 'light' ? 'ig--light' : 'ig--dark')} style={{ '--bg': design.base, '--ink': design.ink }} dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang}>
        <div className="ig-backdrop" style={{ backgroundImage: `url(${artOf(design, true)})` }} aria-hidden="true" />
        <div className="ig-std__in">
          <p className="ig-std__k">{t.std}</p>
          <div className="ig-std__card"><Invitation design={design} occ={d.occ} n1={d.n1} n2={d.n2} date={d.date} time="" lang={lang} voice={t.v} font={d.font} hideBride={d.hideBride} line={(lang === 'en' ? d.lineEn : d.line) || undefined} /></div>
          <p className="ig-std__note">{t.stdNote}</p>
          <div className="ig-row" style={{ justifyContent: 'center' }}>
            <a className="ig-btn" href={gcalUrl(d, t.v)} target="_blank" rel="noopener"><Icon n="cal" size={18} />{t.gcal}</a>
            {sid && <a className="ig-btn ig-btn--ghost" href={icsUrl(d, sid, t.v)} download="save-the-date.ics"><Icon n="cal" size={18} />{t.cal}</a>}
          </div>
          <p className="ig-made"><a href="/">{t.made}</a></p>
        </div>
      </div>
    );
  }
  const mapQuery = [d.venue, d.address].filter(Boolean).join(' ');
  const mapUrl = d.map || (mapQuery ? 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(mapQuery) : '');
  const light = design.tone === 'light';
  const song = d.music === 'custom' && sid ? `/api/t?a=song&id=${sid}&v=${d.songV || 1}` : musicUrl(d.music);
  const o = occById(d.occ);
  const mono = o.two && !d.hideBride ? `${(d.n1 || o.d1).trim()[0] || ''} ${(d.n2 || o.d2).trim()[0] || ''}` : (d.hideBride ? (d.n2 || o.d2) : (d.n1 || o.d1)).trim()[0] || '';
  const over = eventOver(d);
  // «جايين من بعيد؟» shows with the place, until the day is over; the assistant answers from it either way
  const far = farOf(d);
  const farShown = !!far && !hold && !over;
  // «ألوان الحفلة»: under the dress code, in the invitation's voice
  const cols = cleanColors(d.colors);
  const voice = t.v === 'en' ? 'en' : t.v === 'gulf' ? 'gulf' : 'eg';
  const ctxL = { ...ctx, lang, over, setReply: (reply) => setCtx((c) => ({ ...c, reply, formN: 0 })), formN: ctx.formN || 0, openForm: () => setCtx((c) => ({ ...c, formN: (c.formN || 0) + 1 })) };
  const onOpen = () => {
    startMusic();
    if (mode === 'live') ls.write('talla.opened.' + sid, true);
    setTimeout(() => setOpened(true), 1300);
  };
  return (
    <div className={'ig ' + (light ? 'ig--light' : 'ig--dark')} style={{ '--bg': design.base, '--ink': design.ink }} dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang}>
      <div className="ig-backdrop" style={{ backgroundImage: `url(${artOf(design, true)})` }} aria-hidden="true" />
      {song && <audio ref={audio} src={song} loop preload="auto" />}
      {mode !== 'live' && <div className="ig-banner">{mode === 'preview' ? t.preview : <a href={`/create?design=${design.id}&occ=${d.occ}`}>{t.demo}</a>}</div>}
      <div className="ig-tools">
        {d.lang === 'both' && <button type="button" className="ig-pill" onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')}>{lang === 'ar' ? 'English' : 'عربي'}</button>}
        {song && <button type="button" className={'ig-pill ig-music' + (playing ? ' on' : '')} aria-pressed={playing} aria-label={t.music} onClick={toggleMusic}>
          {playing ? <span className="ig-eq" aria-hidden="true"><i /><i /><i /></span> : <Icon n="music" size={16} />}{!playing && opened && <span>{t.playMusic}</span>}
        </button>}
      </div>
      <div className="ig-col">
        <div className="ig-cover">
          <Invitation design={design} occ={d.occ} n1={d.n1} n2={d.n2} date={d.date} time={d.time} venue={hold ? t.newsSoon : d.venue} lang={lang} voice={t.v} font={d.font} still={d.still} hideBride={d.hideBride} line={(lang === 'en' ? d.lineEn : d.line) || undefined} />
          {!opened && <Opener fixed kind={d.opener || design.opener} seal={design.seal} guest={guest ? guest.n : ''} lang={lang} voice={t.v} mono={mono} onOpen={onOpen} />}
          {opened && <a className={'ig-more' + (news && !over ? ' ig-more--news' : '')} href="#details"><span>{news && !over ? newsHead(ctx.raw, guest ? { party: guest.p } : null, t.v) : t.more}</span><Icon n="arrow" size={16} style={{ transform: 'rotate(-90deg)' }} /></a>}
        </div>
        {opened && (
          <div className="ig-body" id="details">
            <NewsCard ctx={ctxL} t={t} lang={lang} />
            {guest && (
              <section className="ig-card ig-guest">
                <p className="ig-kicker">{t.welcome}</p>
                <h2 className="ig-h" style={{ margin: '2px 0 6px' }}>{guest.n}</h2>
                {(guest.t || guest.m > 1) && <p className="ig-dim" style={{ margin: 0 }}>{guest.m > 1 ? `${t.seats}: ${t.seatsN(guest.m)}` : ''}{guest.t ? `${guest.m > 1 ? '، ' : ''}${t.table} ${num(guest.t, lang)}` : ''}</p>}
              </section>
            )}
            {(d.message || d.hosts) && <section className="ig-card ig-msg">{d.hosts && <p className="ig-kicker">{t.hosts} {d.hosts}</p>}{d.message && <p className="ig-quote">{d.message}</p>}</section>}
            {d.gallery && d.gallery.length > 0 && <Gallery ids={d.gallery} t={t} />}
            {over ? <AfterParty d={d} t={t} /> : d.date && <Countdown d={d} t={t} lang={lang} />}
            {!hold && streamOk(d.stream) && <LiveStream d={d} t={t} lang={lang} demo={mode === 'demo'} />}
            {!hold && d.program && d.program.length > 0 && (
              <section className="ig-card"><h3 className="ig-h">{t.program}</h3>
                <ul className="ig-prog">{d.program.map((p, i) => <li key={i}><span>{p.title}</span><b>{t.time(p.time).replace('الساعة ', '')}</b></li>)}</ul>
              </section>
            )}
            {!hold && (d.venue || d.address) && (
              <section className="ig-card"><h3 className="ig-h">{d.party || (d.split && d.split.l1) || t.place}</h3>
                <p className="ig-venue"><Icon n="pin" size={22} /><span><b>{d.venue}</b>{d.address && <><br />{d.address}</>}</span></p>
                <p className="ig-when">{t.date(d.date)}، {t.time(d.time)}</p>
                {mapQuery && <iframe className="ig-map" title={t.place} loading="lazy" referrerPolicy="no-referrer-when-downgrade" src={`https://maps.google.com/maps?q=${encodeURIComponent(mapQuery)}&z=15&output=embed`} />}
                <div className="ig-row">
                  {mapUrl && <a className="ig-btn" href={mapUrl} target="_blank" rel="noopener"><Icon n="pin" size={18} />{t.map}</a>}
                  {!over && <a className="ig-btn ig-btn--ghost" href={gcalUrl(d, t.v)} target="_blank" rel="noopener"><Icon n="cal" size={18} />{t.gcal}</a>}
                  {!over && <a className="ig-btn ig-btn--ghost" href={icsUrl(d, sid, t.v)} download="invitation.ics"><Icon n="cal" size={18} />{t.cal}</a>}
                </div>
                {d.dress && <p className="ig-dress"><b>{t.dress}:</b> {d.dress}</p>}
                {cols && <Colors cols={cols} voice={voice} />}
              </section>
            )}
            {!hold && !(d.venue || d.address) && (d.dress || cols) && (
              <section className="ig-card"><h3 className="ig-h">{t.dress}</h3>
                {d.dress && <p className="ig-dress" style={{ marginTop: 0 }}>{d.dress}</p>}
                {cols && <Colors cols={cols} voice={voice} />}
              </section>
            )}
            {!hold && d.split && !d.party && (d.split.venue || d.split.address) && (
              <section className="ig-card"><h3 className="ig-h">{d.split.l2}</h3>
                <p className="ig-venue"><Icon n="pin" size={22} /><span><b>{d.split.venue}</b>{d.split.address && <><br />{d.split.address}</>}</span></p>
                <p className="ig-when">{t.date(d.split.date || d.date)}، {t.time(d.split.time || d.time)}</p>
                <div className="ig-row">
                  <a className="ig-btn" href={d.split.map || 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent([d.split.venue, d.split.address].filter(Boolean).join(' '))} target="_blank" rel="noopener"><Icon n="pin" size={18} />{t.map}</a>
                  {!over && <a className="ig-btn ig-btn--ghost" href={gcalUrl({ ...d, ...d.split }, t.v)} target="_blank" rel="noopener"><Icon n="cal" size={18} />{t.gcal}</a>}
                </div>
              </section>
            )}
            {farShown && <FarCard far={far} t={t} />}
            {d.story && d.story.length > 0 && (
              <section className="ig-card"><h3 className="ig-h">{t.story}</h3>
                <ol className="ig-story">{d.story.map((s, i) => <li key={i}><b>{num(s.year, lang)}</b><span>{s.text}</span></li>)}</ol>
              </section>
            )}
            {!over && !hold && <Rsvp ctx={ctxL} t={t} lang={lang} />}
            <Gifts ctx={ctxL} t={t} lang={lang} />
            <Faq d={d} t={t} far={far} farShown={farShown} cols={cols} voice={voice} />
            <Social ctx={ctxL} t={t} />
            <a className="ig-made" href="/"><Mark size={22} />{mode === 'demo' ? t.demo : t.made}</a>
            {mode === 'live' && <button type="button" className="ig-link" style={{ alignSelf: 'center' }} onClick={() => { ls.write('talla.opened.' + sid, false); location.reload(); }}><Icon n="repeat" size={14} /> {t.replay}</button>}
          </div>
        )}
      </div>
    </div>
  );
}

function Social({ ctx, t }) {
  const [items, setItems, reload] = useAlbum(ctx);
  return (
    <>
      <Wishes ctx={ctx} t={t} items={items} reload={reload} />
      {ctx.d.album !== false && <Album ctx={ctx} t={t} items={items} setItems={setItems} reload={reload} />}
    </>
  );
}

Promise.race([loadDesigns(), new Promise((r) => setTimeout(r, 1500))]).then(() => createRoot(document.getElementById('app')).render(new URLSearchParams(location.search).get('vote') ? <VotePage /> : <App />));
