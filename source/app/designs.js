// Invitation design catalog. Text zones are % of the 9:16 card height.
import { PALETTE } from './palette.js';

export const OCCASIONS = [
  { id: 'wedding', ar: 'فرح', en: 'Wedding', two: true, l1: 'اسم العروسة', l2: 'اسم العريس', d1: 'سلمى', d2: 'آدم', line: 'بكل الحب، بندعوكم لحفل زفاف', lineEn: 'Together with their families, invite you to celebrate their wedding' },
  { id: 'engage', ar: 'خطوبة', en: 'Engagement', two: true, l1: 'اسمها', l2: 'اسمه', d1: 'مريم', d2: 'يوسف', line: 'تعالوا نفرح سوا بخطوبة', lineEn: 'Join us to celebrate the engagement of' },
  { id: 'katb', ar: 'كتب كتاب', en: 'Katb Ketab', two: true, l1: 'اسم العروسة', l2: 'اسم العريس', d1: 'نور', d2: 'عمر', line: 'بندعوكم لحضور عقد قران', lineEn: 'You are invited to the marriage contract of' },
  { id: 'henna', ar: 'حنّة', en: 'Henna night', two: false, l1: 'اسم العروسة', d1: 'سلمى', line: 'بندعوكم لليلة حنّة', lineEn: 'Join us for the henna night of' },
  { id: 'sebou', ar: 'سبوع', en: 'Newborn', two: false, l1: 'اسم المولود', d1: 'يونس', line: 'نوّر الدنيا! بندعوكم لسبوع', lineEn: 'A new light arrived! Celebrate with us' },
  { id: 'bday', ar: 'عيد ميلاد', en: 'Birthday', two: false, l1: 'اسم صاحب العيد', d1: 'ملك', line: 'بندعوكم لعيد ميلاد', lineEn: 'You are invited to the birthday of' },
  { id: 'grad', ar: 'تخرّج', en: 'Graduation', two: false, l1: 'اسم الخرّيج', d1: 'زياد', line: 'بندعوكم لحفلة تخرّج', lineEn: 'Celebrate the graduation of' },
  { id: 'gather', ar: 'لمّة', en: 'Gathering', two: false, l1: 'اسم اللمّة', d1: 'لمّة العيلة', line: 'مستنيينكم في', lineEn: 'You are warmly invited to' }
];

export const DESIGNS = [
  { id: 'velvet', ar: 'مخمل ملكي', en: 'Royal Velvet', occ: ['wedding',  'katb'], opener: 'curtain', foil: 'gold', ink: '#5E0B22', soft: '#7A4B3A', zone: [36, 76], seal: 'wine', tone: 'light', base: '#5E0B22', style: 'intl' },
  { id: 'marble', ar: 'رخام ودهب', en: 'Marble & Gold', occ: ['wedding',  'engage'], opener: 'seal', foil: 'gold', ink: '#3A3128', soft: '#6E655B', zone: [30, 73], seal: 'gold', tone: 'light', base: '#EDEBE7', style: 'intl' },
  { id: 'nile', ar: 'غروب النيل', en: 'Nile Sunset', occ: ['gather',  'engage'], opener: 'ribbon', foil: 'none', ink: '#FFF6E6', soft: '#FFE7CF', zone: [12, 44], seal: 'gold', tone: 'dark', base: '#6E3478', style: 'eg' },
  { id: 'glass', ar: 'زجاج معشّق', en: 'Stained Glass', occ: ['henna',  'katb'], opener: 'door', foil: 'gold', ink: '#F3E6C8', soft: '#D9C7A4', zone: [65, 94], seal: 'gold', tone: 'dark', base: '#1B1018', style: 'eg' },
  { id: 'silk', ar: 'حرير شامبين', en: 'Champagne Silk', occ: ['engage',  'wedding'], opener: 'ribbon', foil: 'rose', ink: '#5A3B26', soft: '#7C5C45', zone: [30, 70], seal: 'blush', tone: 'light', base: '#E2C9A6', style: 'intl', look: 'classic', fx: 'petals', fxc: ['#FFFFFF', '#F3E3CC'] },
  { id: 'cairo_night', ar: 'ليل القاهرة', en: 'Cairo Night', occ: ['henna',  'gather'], opener: 'door', foil: 'silver', ink: '#F2F2FA', soft: '#C9CBE6', zone: [22, 58], seal: 'navy', tone: 'dark', base: '#0A1030', style: 'eg' },
  { id: 'paper_seal', ar: 'ورق وختم', en: 'Paper & Seal', occ: ['katb'], opener: 'seal', foil: 'gold', ink: '#3B2E22', soft: '#6A5A48', zone: [20, 66], seal: 'wine', tone: 'light', base: '#F7F1E4', style: 'intl', look: 'classic', font: 'naskh' },
  { id: 'leather', ar: 'جلد زمرّد', en: 'Emerald Leather', occ: ['grad',  'katb'], opener: 'door', foil: 'gold', ink: '#F1E6C9', soft: '#CFC1A0', zone: [36, 68], seal: 'gold', tone: 'dark', base: '#0E4A3A', style: 'intl', look: 'classic', font: 'naskh' },
  { id: 'marble_black', ar: 'رخام أسود', en: 'Black Marble', occ: ['grad',  'bday'], opener: 'seal', foil: 'gold', ink: '#F4EBD8', soft: '#CFC5B2', zone: [30, 73], seal: 'gold', tone: 'dark', base: '#101113', style: 'intl', look: 'bigdate' },
  { id: 'balloons', ar: 'بالونات', en: 'Balloons', occ: ['bday'], opener: 'ribbon', foil: 'gold', ink: '#6B4038', soft: '#8A6A60', zone: [38, 74], seal: 'blush', tone: 'light', base: '#FCE7E4', style: 'intl', look: 'modern', font: 'modern', fx: 'rise', fxc: ['#FFFFFF', '#FCE7E4'] },
  { id: 'clouds', ar: 'غيوم وقمر', en: 'Clouds & Moon', occ: ['sebou'], opener: 'curtain', foil: 'rose', ink: '#4B3B72', soft: '#6C5A8E', zone: [40, 70], seal: 'blush', tone: 'light', base: '#C9C3EF', style: 'intl', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#E8E0FF'] },
  { id: 'velvet_emerald', ar: 'زمرّد ملكي', en: 'Royal Emerald', occ: ['katb',  'henna'], opener: 'door', foil: 'gold', ink: '#0B3A2A', soft: '#4F5A4C', zone: [36, 76], seal: 'gold', tone: 'light', base: '#0A4632', style: 'intl' },
  { id: 'velvet_navy', ar: 'كحلي ملكي', en: 'Royal Navy', occ: ['wedding',  'grad'], opener: 'curtain', foil: 'gold', ink: '#0E1A4A', soft: '#4A4F6A', zone: [36, 76], seal: 'navy', tone: 'light', base: '#0C1747', style: 'intl' },
  { id: 'marble_rose', ar: 'رخام وردي', en: 'Rose Marble', occ: ['engage',  'sebou'], opener: 'seal', foil: 'rose', ink: '#5A3A34', soft: '#8A6A60', zone: [30, 73], seal: 'blush', tone: 'light', base: '#EFE0DB', style: 'intl', look: 'classic', fx: 'petals', fxc: ['#F4C9C2', '#FFFFFF'] },
  { id: 'najdi', ar: 'نجدي ذهبي', en: 'Najdi Gold', occ: ['wedding', 'katb'], style: 'sa', opener: 'door', foil: 'gold', ink: '#4A2E1A', soft: '#7A5A40', zone: [27, 83], seal: 'gold', tone: 'light', base: '#8A5A2B', look: 'classic', font: 'naskh' },
  { id: 'najdi_door', ar: 'باب نجدي', en: 'Najdi Door', occ: ['katb', 'gather'], style: 'sa', opener: 'door', foil: 'gold', ink: '#4A2E1A', soft: '#7A5A40', zone: [23, 58], seal: 'gold', tone: 'light', base: '#6E4426', look: 'editorial', font: 'naskh' },
  { id: 'asiri', ar: 'قط عسيري', en: 'Asiri Colours', occ: ['henna', 'gather'], style: 'sa', opener: 'ribbon', foil: 'gold', ink: '#2A1E1A', soft: '#5A4A40', zone: [27, 74], seal: 'wine', tone: 'light', base: '#C52430', look: 'modern' },
  { id: 'sadu_blush', ar: 'سدو وردي', en: 'Blush Sadu', occ: ['engage', 'henna'], style: 'kw', opener: 'seal', foil: 'rose', ink: '#5B2A33', soft: '#8B5F66', zone: [25, 76], seal: 'blush', tone: 'light', base: '#C66D7B', look: 'classic', fx: 'petals', fxc: ['#F2C4CB', '#E59AA7', '#FFFFFF'] },
  { id: 'sadu_heritage', ar: 'سدو تراثي', en: 'Heritage Sadu', occ: ['gather', 'wedding'], style: 'gulf', opener: 'door', foil: 'gold', ink: '#3B1F1A', soft: '#6B4A3A', zone: [27, 74], seal: 'wine', tone: 'light', base: '#7A1E22', look: 'bigdate', font: 'naskh' },
  { id: 'talli', ar: 'تلّي إماراتي', en: 'Emirati Talli', occ: ['wedding', 'engage'], style: 'ae', opener: 'ribbon', foil: 'gold', ink: '#3B2A1E', soft: '#7B6650', zone: [25, 76], seal: 'gold', tone: 'light', base: '#EFE3CD', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'nashl_green', ar: 'ليلة الحنّاء', en: 'Henna Night Green', occ: ['henna'], style: 'gulf', opener: 'curtain', foil: 'gold', ink: '#F3E6C4', soft: '#CBBE98', zone: [46, 87], seal: 'gold', tone: 'dark', base: '#0A4532', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFF6DA'] },
  { id: 'mashrabiya', ar: 'مشربية', en: 'Mashrabiya', occ: ['wedding', 'katb'], style: 'eg', opener: 'door', foil: 'gold', ink: '#4A1420', soft: '#7A4A50', zone: [24, 82], seal: 'wine', tone: 'light', base: '#43101C', look: 'classic', font: 'naskh' },
  { id: 'khayamiya', ar: 'خيامية', en: 'Khayamiya', occ: ['henna', 'gather'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#7A1A1E', soft: '#7A4A40', zone: [22, 76], seal: 'wine', tone: 'light', base: '#A9242C', look: 'classic' },
  { id: 'girih', ar: 'نجمة إسلامية', en: 'Islamic Star', occ: ['katb', 'wedding'], style: 'gulf', opener: 'door', foil: 'gold', ink: '#F2E6C9', soft: '#C9BB98', zone: [24, 82], seal: 'gold', tone: 'dark', base: '#0D2B3E', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'andalus_arch', ar: 'قوس أندلسي', en: 'Andalusian Arch', occ: ['katb', 'engage'], style: 'intl', opener: 'seal', foil: 'gold', ink: '#3E2E1E', soft: '#6E5E4A', zone: [26, 86], seal: 'wine', tone: 'light', base: '#B4533A', look: 'classic', font: 'naskh' },
  { id: 'lotus', ar: 'لوتس فرعوني', en: 'Pharaonic Lotus', occ: ['engage', 'wedding'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#4A3418', soft: '#7A6440', zone: [29, 79], seal: 'gold', tone: 'light', base: '#2A5DA8', look: 'bigdate', font: 'naskh' },
  { id: 'pearl_sea', ar: 'لؤلؤ الخليج', en: 'Gulf Pearls', occ: ['wedding', 'engage'], style: 'kw', opener: 'curtain', foil: 'gold', ink: '#F3ECE2', soft: '#BFD3D6', zone: [26, 81], seal: 'gold', tone: 'dark', base: '#0A3A47', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#BFF0EA'] },
  { id: 'dunes', ar: 'كثبان وردية', en: 'Rose Dunes', occ: ['engage', 'wedding'], style: 'ae', opener: 'ribbon', foil: 'rose', ink: '#6A3A40', soft: '#946065', zone: [20, 60], seal: 'blush', tone: 'light', base: '#E2A48D', look: 'editorial', font: 'modern' },
  { id: 'cairo_dawn', ar: 'فجر القاهرة', en: 'Cairo Dawn', occ: ['katb', 'gather'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#3A3550', soft: '#6A6480', zone: [23, 68], seal: 'navy', tone: 'light', base: '#3A3550', look: 'editorial', font: 'naskh' },
  { id: 'palms', ar: 'نخيل وبراجيل', en: 'Palms & Barjeel', occ: ['gather', 'wedding'], style: 'ae', opener: 'door', foil: 'gold', ink: '#4A2E1E', soft: '#7A5A40', zone: [16, 62], seal: 'gold', tone: 'light', base: '#8A5A2B', look: 'bigdate', font: 'modern' },
  { id: 'ghabga', ar: 'غبقة الكويت', en: 'Kuwait Ghabga', occ: ['gather'], style: 'kw', opener: 'seal', foil: 'gold', ink: '#F3EAD3', soft: '#BFD0D0', zone: [22, 56], seal: 'navy', tone: 'dark', base: '#06283A', look: 'bigdate', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'fanous', ar: 'فوانيس رمضان', en: 'Ramadan Lanterns', occ: ['gather'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#FFF1D6', soft: '#C9C3E6', zone: [34, 84], seal: 'gold', tone: 'dark', base: '#0E1A4A', look: 'bigdate', fx: 'sparkle', fxc: ['#FFE7A6', '#FFD38A'] },
  { id: 'dallah', ar: 'دلّة وفنجان', en: 'Dallah & Finjan', occ: ['gather'], style: 'gulf', opener: 'door', foil: 'gold', ink: '#F3E3C3', soft: '#CBB596', zone: [16, 62], seal: 'gold', tone: 'dark', base: '#3A1F14', look: 'editorial', font: 'naskh' },
  { id: 'rings', ar: 'دبلتين', en: 'Two Rings', occ: ['engage'], style: 'intl', opener: 'ribbon', foil: 'gold', ink: '#5A3A3A', soft: '#8A6A68', zone: [30, 79], seal: 'blush', tone: 'light', base: '#F3D9D4', look: 'classic', fx: 'petals', fxc: ['#F4B6C2', '#F9D5DC', '#FFFFFF'] },
  { id: 'mehndi', ar: 'نقش الحنّة', en: 'Henna Lace', occ: ['henna'], style: 'gulf', opener: 'ribbon', foil: 'gold', ink: '#5A2410', soft: '#8A5A40', zone: [24, 80], seal: 'wine', tone: 'light', base: '#C8642C', look: 'classic' },
  { id: 'ibrik', ar: 'إبريق السبوع', en: 'Sebou Ewer', occ: ['sebou'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#1F3A5A', soft: '#4A6A8A', zone: [19, 54], seal: 'navy', tone: 'light', base: '#8EC0E6', look: 'modern', fx: 'rise', fxc: ['#FFFFFF', '#CFE5F7'] },
  { id: 'qolla', ar: 'قلّة السبوع', en: 'Sebou Jug', occ: ['sebou'], style: 'eg', opener: 'ribbon', foil: 'rose', ink: '#6A2A40', soft: '#9A5A70', zone: [19, 54], seal: 'blush', tone: 'light', base: '#F2AFC2', look: 'modern', fx: 'rise', fxc: ['#FFFFFF', '#F8D3DE'] },
  { id: 'crescent_baby', ar: 'هلال ونجوم', en: 'Moon & Stars', occ: ['sebou'], style: 'gulf', opener: 'curtain', foil: 'gold', ink: '#5A4A3A', soft: '#8A7A6A', zone: [41, 84], seal: 'gold', tone: 'light', base: '#E8D5C4', look: 'classic', fx: 'sparkle', fxc: ['#F6D58A', '#FFFFFF'] },
  { id: 'bunting', ar: 'أعلام ملوّنة', en: 'Pastel Bunting', occ: ['bday', 'sebou'], style: 'intl', opener: 'ribbon', foil: 'gold', ink: '#4A4060', soft: '#7A7090', zone: [27, 76], seal: 'blush', tone: 'light', base: '#F5B5C3', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#F5B5C3', '#AEE1D2', '#F8D98C', '#C9B7EC', '#A9D3F2'] },
  { id: 'confetti_noir', ar: 'كونفيتي دهبي', en: 'Gold Confetti', occ: ['bday', 'grad'], style: 'intl', opener: 'seal', foil: 'gold', ink: '#F4E9D2', soft: '#BFB49E', zone: [25, 77], seal: 'gold', tone: 'dark', base: '#17161B', look: 'bigdate', font: 'modern', fx: 'confetti', fxc: ['#E9C46A', '#F6E3A8', '#C9A24C'] },
  { id: 'neon', ar: 'نيون', en: 'Neon Night', occ: ['bday'], style: 'intl', opener: 'curtain', foil: 'none', ink: '#FFE9F6', soft: '#D7C2E6', zone: [22, 79], seal: 'blush', tone: 'dark', base: '#2A1636', look: 'modern', font: 'modern', fx: 'sparkle', fxc: ['#FF3FA4', '#3FE6FF'] },
  { id: 'sprinkles', ar: 'سبرينكلز', en: 'Sprinkles', occ: ['bday'], style: 'intl', opener: 'ribbon', foil: 'rose', ink: '#4A3550', soft: '#7A6580', zone: [29, 72], seal: 'blush', tone: 'light', base: '#F6B9C9', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#FF7BA9', '#FFD35C', '#6FD8B6', '#7DB8FF', '#B98CF2'] },
  { id: 'cake', ar: 'تورتة', en: 'Birthday Cake', occ: ['bday'], style: 'intl', opener: 'ribbon', foil: 'gold', ink: '#5A3A48', soft: '#8A6A78', zone: [10, 55], seal: 'blush', tone: 'light', base: '#F3C1CF', look: 'modern', font: 'modern', fx: 'rise', fxc: ['#FFFFFF', '#FCE3EA'] },
  { id: 'caps', ar: 'قبعات التخرّج', en: 'Graduation Caps', occ: ['grad'], style: 'intl', opener: 'curtain', foil: 'gold', ink: '#F2E8D0', soft: '#B8C0D8', zone: [30, 82], seal: 'navy', tone: 'dark', base: '#0A1434', look: 'bigdate', font: 'modern', fx: 'confetti', fxc: ['#E9C46A', '#F6E3A8', '#FFFFFF'] },
  { id: 'laurel', ar: 'إكليل الغار', en: 'Laurel Wreath', occ: ['grad'], style: 'intl', opener: 'seal', foil: 'gold', ink: '#1F3A2E', soft: '#5A6A58', zone: [32, 69], seal: 'wine', tone: 'light', base: '#1F3A2E', look: 'classic', font: 'naskh' },
  { id: 'diploma', ar: 'شهادة', en: 'Diploma', occ: ['grad'], style: 'intl', opener: 'seal', foil: 'gold', ink: '#2A2418', soft: '#5A5040', zone: [22, 76], seal: 'gold', tone: 'light', base: '#163A2C', look: 'classic', font: 'naskh' },
  { id: 'full_yasmin', ar: 'فل وياسمين', en: 'Jasmine Garlands', occ: ['wedding', 'katb', 'henna'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#F6EEDC', soft: '#C9D8CE', zone: [34, 76], seal: 'gold', tone: 'dark', base: '#0C3A30', look: 'classic', fx: 'petals', fxc: ['#FFFFFF', '#F3EEE2'] },
  { id: 'ward_taifi', ar: 'ورد طائفي', en: 'Taif Roses', occ: ['wedding', 'engage'], style: 'sa', opener: 'ribbon', foil: 'rose', ink: '#5A2A38', soft: '#8A5A68', zone: [31, 71], seal: 'blush', tone: 'light', base: '#E07A93', look: 'editorial', fx: 'petals', fxc: ['#F4B6C2', '#E98FA6', '#FFFFFF'] },
  { id: 'zahr', ar: 'زهر البرتقال', en: 'Orange Blossom', occ: ['engage', 'wedding'], style: 'intl', opener: 'seal', foil: 'gold', ink: '#3A4A32', soft: '#6A7A60', zone: [37, 84], seal: 'gold', tone: 'light', base: '#2F5B33', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#FFF6E0'] },
  { id: 'jidariya', ar: 'جدارية', en: 'Fresco', occ: ['wedding', 'engage', 'gather'], style: 'intl', opener: 'door', foil: 'gold', ink: '#5A3020', soft: '#8A6A50', zone: [20, 81], seal: 'wine', tone: 'light', base: '#A8553E', look: 'classic', font: 'naskh' },
  { id: 'nuba', ar: 'أطباق نوبية', en: 'Nubian Plates', occ: ['bday', 'henna', 'gather'], style: 'eg', opener: 'door', foil: 'gold', ink: '#1C3A5C', soft: '#3D5A78', zone: [37, 81], seal: 'gold', tone: 'light', base: '#2D6CAE', look: 'bigdate', font: 'modern', fx: 'confetti', fxc: ['#C8326E', '#E8892A', '#E9B93A', '#3E9A5C', '#6A3E98'] },
  { id: 'bisht', ar: 'بشت وزري', en: 'Bisht & Zari', occ: ['grad', 'katb'], style: 'gulf', opener: 'seal', foil: 'gold', ink: '#2B2118', soft: '#6A5A47', zone: [27, 89], seal: 'gold', tone: 'light', base: '#17120F', look: 'classic', font: 'naskh' },
  { id: 'hon', ar: 'هون السبوع', en: 'Sebou Mortar', occ: ['sebou'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#4A3426', soft: '#7A6250', zone: [28, 71], seal: 'blush', tone: 'light', base: '#B98A3E', look: 'modern', fx: 'sparkle', fxc: ['#FFFFFF', '#F6E3B0'] },
  { id: 'camp', ar: 'ليلة البر', en: 'Desert Camp', occ: ['bday', 'gather'], style: 'kw', opener: 'curtain', foil: 'gold', ink: '#F6EAD2', soft: '#CDBFD6', zone: [9, 50], seal: 'gold', tone: 'dark', base: '#0B1030', look: 'bigdate', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'deco', ar: 'ديكو مصري', en: 'Egyptian Deco', occ: ['grad', 'bday'], style: 'eg', opener: 'door', foil: 'gold', ink: '#14302F', soft: '#5B5444', zone: [24, 62], seal: 'gold', tone: 'light', base: '#0F4C4E', look: 'bigdate', font: 'modern', fx: 'sparkle', fxc: ['#C9A24C', '#E9C46A'] },
  { id: 'ghaf', ar: 'شجرة الغاف', en: 'Ghaf Tree', occ: ['sebou'], style: 'ae', opener: 'ribbon', foil: 'gold', ink: '#4A3A2E', soft: '#7A6A5C', zone: [27, 58], seal: 'blush', tone: 'light', base: '#E9D6C2', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#F4E3D3', '#DCE6D0'] },
  { id: 'ghorbal', ar: 'غربال السبوع', en: 'Sebou Sieve', occ: ['sebou'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#3E4A3C', soft: '#6B7666', zone: [31, 69], seal: 'blush', tone: 'light', base: '#DCE4D3', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#F4D3D6', '#FFFFFF', '#D6E6F2'] },
  { id: 'ula', ar: 'مناطيد العُلا', en: 'AlUla Balloons', occ: ['grad', 'bday'], style: 'sa', opener: 'door', foil: 'gold', ink: '#2E2747', soft: '#574B6B', zone: [26, 63], seal: 'navy', tone: 'light', base: '#8F8FB9', look: 'bigdate', font: 'modern', fx: 'sparkle', fxc: ['#FFE7C2', '#FFFFFF'] },
  { id: 'reef', ar: 'شعاب البحر الأحمر', en: 'Red Sea Reef', occ: ['bday', 'sebou'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#0F3B5C', soft: '#28597A', zone: [24, 63], seal: 'navy', tone: 'light', base: '#6ACADC', look: 'modern', font: 'modern', fx: 'rise', fxc: ['#FFFFFF', '#D9F6F8'] },
  { id: 'bakhoor', ar: 'طيب وبخور', en: 'Oud & Incense', occ: ['henna', 'engage'], style: 'ae', opener: 'door', foil: 'gold', ink: '#F6E9D4', soft: '#D9C2B4', zone: [44, 88], seal: 'wine', tone: 'dark', base: '#491A3D', look: 'classic', font: 'naskh', fx: 'rise', fxc: ['#FFC98A', '#F3D6F0'] },
  { id: 'kites', ar: 'طيارات ورق', en: 'Paper Kites', occ: ['grad', 'bday'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#173A5E', soft: '#3E5F80', zone: [44, 76], seal: 'navy', tone: 'light', base: '#93C4E2', look: 'bigdate', font: 'modern', fx: 'confetti', fxc: ['#E84A7F', '#F5B700', '#13A3A0', '#2E7BD6', '#FFFFFF'] },
  { id: 'hewar', ar: 'الناقة وحوارها', en: 'Camel & Calf', occ: ['sebou'], style: 'gulf', opener: 'ribbon', foil: 'gold', ink: '#5A3C28', soft: '#7E6450', zone: [23, 68], seal: 'gold', tone: 'light', base: '#F6F0E6', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#E9C46A', '#F6E3A8'] },
  { id: 'balcony', ar: 'بلكونة ورد', en: 'Flower Balcony', occ: ['engage', 'henna'], style: 'eg', opener: 'door', foil: 'rose', ink: '#5C1F3C', soft: '#7E5462', zone: [42, 87], seal: 'wine', tone: 'light', base: '#AD3F6C', look: 'classic', fx: 'petals', fxc: ['#D81B60', '#EC407A', '#F48FB1'] },
  { id: 'astrolabe', ar: 'أسطرلاب', en: 'Astrolabe', occ: ['grad', 'bday'], style: 'kw', opener: 'seal', foil: 'gold', ink: '#F4E8CC', soft: '#C9CFEA', zone: [14, 59], seal: 'navy', tone: 'dark', base: '#13226A', look: 'bigdate', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'cotton', ar: 'قطن مصري', en: 'Egyptian Cotton', occ: ['sebou'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#4E3B33', soft: '#7C6A60', zone: [11, 55], seal: 'blush', tone: 'light', base: '#E9D8C8', look: 'modern', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#F6EFE6'] },
  { id: 'roshan', ar: 'روشان حجازي', en: 'Hejazi Roshan', occ: ['katb', 'henna'], style: 'sa', opener: 'door', foil: 'gold', ink: '#1F4A46', soft: '#5E6B60', zone: [48, 86], seal: 'gold', tone: 'light', base: '#2E6B66', look: 'editorial', font: 'naskh' },
  { id: 'sabbora', ar: 'سبّورة الفصل', en: 'Classroom Chalkboard', occ: ['grad', 'gather'], style: 'eg', opener: 'seal', foil: 'none', ink: '#F4F2EA', soft: '#C9D5CB', zone: [22, 76], pad: 12, seal: 'gold', tone: 'dark', base: '#23392F', look: 'bigdate', fx: 'confetti', fxc: ['#F4D774', '#F3A9BC', '#A3D2F0', '#F3F1E8'] },
  { id: 'tulle', ar: 'تُل وتلّي', en: 'Tulle & Talli', occ: ['sebou'], style: 'ae', opener: 'curtain', foil: 'gold', ink: '#3D5570', soft: '#667A90', zone: [26, 84], pad: 16, seal: 'gold', tone: 'light', base: '#B8CADA', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'cinema', ar: 'سينما زمان', en: 'Old Cinema', occ: ['grad', 'bday'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#2B1A12', soft: '#6B4A35', zone: [27, 70], pad: 17, seal: 'wine', tone: 'light', base: '#2A0A12', look: 'bigdate', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'], music: 'waltz' },
  { id: 'mandoos', ar: 'مندوس العروس', en: "Bride's Mandoos", occ: ['katb', 'henna'], style: 'kw', opener: 'door', foil: 'gold', ink: '#1F4740', soft: '#5B716A', zone: [6, 57], seal: 'gold', tone: 'light', base: '#E5ECE5', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#F6F1E4'] },
  { id: 'tatreez', ar: 'تطريز ستّي', en: "Grandma's Cross-Stitch", occ: ['sebou', 'bday'], style: 'eg', opener: 'ribbon', foil: 'rose', ink: '#4A3428', soft: '#7E6A5C', zone: [35, 84], seal: 'blush', tone: 'light', base: '#F3EBDB', look: 'classic', fx: 'petals', fxc: ['#F2AEBE', '#FFFFFF', '#9FC3E8'] },
  { id: 'reesha', ar: 'ريشة الصقر', en: 'Falcon Feather', occ: ['grad', 'gather'], style: 'ae', opener: 'seal', foil: 'gold', ink: '#F4E9D3', soft: '#BCCBCC', zone: [55, 93], seal: 'navy', tone: 'dark', base: '#0D2633', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'sharbat', ar: 'شربات الفرح', en: 'Celebration Sharbat', occ: ['katb', 'engage'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#5A1424', soft: '#86595D', zone: [9, 64], seal: 'wine', tone: 'light', base: '#8E1B32', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#C61F45', '#E0607C', '#F4B6C2'] },
  { id: 'khuzama', ar: 'خزامى نجد', en: 'Najd Lavender', occ: ['sebou', 'henna'], style: 'sa', opener: 'ribbon', foil: 'rose', ink: '#47335F', soft: '#776A8A', zone: [23, 67], seal: 'blush', tone: 'light', base: '#7E64B4', look: 'classic', fx: 'petals', fxc: ['#B9A6E4', '#8467C2', '#FFFFFF'] },
  { id: 'shamadan', ar: 'شمعدان الزفّة', en: 'Zaffa Candelabra', occ: ['henna', 'wedding'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#F8EAD2', soft: '#DCC3AA', zone: [10, 48], seal: 'wine', tone: 'dark', base: '#2A0B1A', look: 'classic', fx: 'rise', fxc: ['#FFC98A', '#FFE7B0'] },
  { id: 'shera', ar: 'شراع السدو', en: 'Sadu Sail', occ: ['sebou', 'bday'], style: 'kw', opener: 'ribbon', foil: 'gold', ink: '#28495A', soft: '#5E7782', zone: [21, 55], seal: 'navy', tone: 'light', base: '#CFE2EA', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFFFFF', '#FFE7A6'] },
  { id: 'sahel', ar: 'صيف الساحل', en: 'Sahel Summer', occ: ['grad', 'gather'], style: 'eg', opener: 'seal', foil: 'none', ink: '#0E4A5A', soft: '#4C7680', zone: [37, 71], seal: 'navy', tone: 'light', base: '#F3E7D2', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#EE6B5B', '#F7C531', '#17A3A6', '#FFFFFF'] },
  { id: 'murtaasha', ar: 'ذهب العروس', en: "Bride's Gold", occ: ['katb', 'henna'], style: 'ae', opener: 'ribbon', foil: 'gold', ink: '#4A2228', soft: '#7A5A55', zone: [11, 56], pad: 16, seal: 'wine', tone: 'light', base: '#86182E', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'cartouche', ar: 'خرطوش ملكي', en: 'Royal Cartouche', occ: ['grad', 'bday'], style: 'eg', opener: 'door', foil: 'gold', ink: '#F8EBCB', soft: '#CBD3EC', zone: [27, 75], pad: 18, seal: 'navy', tone: 'dark', base: '#16296E', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'nakheel', ar: 'سعف وبامبس', en: 'Palm & Pampas', occ: ['engage', 'sebou'], style: 'sa', opener: 'seal', foil: 'none', ink: '#5E3526', soft: '#86624F', zone: [27, 71], pad: 19, seal: 'blush', tone: 'light', base: '#E8CBB3', look: 'modern', fx: 'petals', fxc: ['#F4E9D8', '#E6C3B4', '#FFFFFF'] },
  { id: 'jawab', ar: 'جواب غرام', en: 'Airmail Love Letter', occ: ['katb', 'engage'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#22325C', soft: '#5E6784', zone: [14, 63], pad: 16, seal: 'wine', tone: 'light', base: '#C6D4DE', look: 'classic', fx: 'petals', fxc: ['#FFFFFF', '#FBE3E8', '#F6D3DA'] },
  { id: 'farda', ar: 'ليلة الفرضة', en: 'Harbour Fireworks', occ: ['grad', 'gather'], style: 'kw', opener: 'curtain', foil: 'gold', ink: '#FBF1DC', soft: '#CFC6EA', zone: [39, 73], seal: 'navy', tone: 'dark', base: '#1E2663', look: 'bigdate', fx: 'sparkle', fxc: ['#FFE7A6', '#FFB3D1', '#A8F0FF'] },
  { id: 'bashnin', ar: 'بشنين وشموع', en: 'Lotus & Candles', occ: ['sebou', 'henna'], style: 'eg', opener: 'ribbon', foil: 'rose', ink: '#4B2E4A', soft: '#7A6478', zone: [24, 75], seal: 'blush', tone: 'light', base: '#D9C4D3', look: 'classic', fx: 'petals', fxc: ['#FFFFFF', '#FAD6DE', '#F2B9C6'] },
  { id: 'sidr', ar: 'عسل السدر', en: 'Sidr Honey', occ: ['bday', 'sebou'], style: 'ae', opener: 'ribbon', foil: 'gold', ink: '#5A3510', soft: '#87613A', zone: [38, 70], pad: 14, seal: 'gold', tone: 'light', base: '#C98A2B', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'malbas', ar: 'ملبّس الفرح', en: 'Sugared Almonds', occ: ['katb', 'wedding'], style: 'eg', opener: 'ribbon', foil: 'rose', ink: '#5B2E3A', soft: '#8A6570', zone: [20, 72], seal: 'blush', tone: 'light', base: '#F3D9D3', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#F6CAD3', '#DDD3F2'] },
  { id: 'najdmod', ar: 'نجد مودرن', en: 'Modern Najd', occ: ['grad', 'gather'], style: 'sa', opener: 'door', foil: 'none', ink: '#2E4E8F', soft: '#6B5E57', zone: [39, 93], seal: 'navy', tone: 'light', base: '#F3E8D3', look: 'bigdate', font: 'modern', fx: 'confetti', fxc: ['#E0613A', '#F0AE3A', '#1F7F7A', '#2E4E8F'] },
  { id: 'khabar', ar: 'الخبر السعيد', en: 'The Happy News', occ: ['engage', 'grad'], style: 'eg', opener: 'seal', foil: 'none', ink: '#231D1A', soft: '#5B4D42', zone: [24, 68.4], pad: 10, seal: 'wine', tone: 'light', base: '#5A3622', look: 'bigdate', fx: 'confetti', fxc: ['#231D1A', '#B3202B', '#FFFDF6', '#8C7B66'] },
  { id: 'baytoud', ar: 'البيت العود', en: 'The Old Family House', occ: ['henna', 'katb'], style: 'kw', opener: 'door', foil: 'gold', ink: '#1D3B66', soft: '#5C6B80', zone: [35.5, 81.5], pad: 17, seal: 'navy', tone: 'light', base: '#ECE7DE', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#1C93B0', '#EA8C16', '#BC1236', '#128552'] },
  { id: 'tannoura', ar: 'ليلة التنورة', en: 'Tannoura Night', occ: ['henna', 'gather'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#FBEFD8', soft: '#E0CBB8', zone: [9, 42], seal: 'wine', tone: 'dark', base: '#1E1230', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFB268', '#7FD8D2'], music: 'zaffa' },
  { id: 'thuraya', ar: 'ثريا اللؤلؤ', en: 'Pearl Chandelier', occ: ['wedding', 'bday'], style: 'kw', opener: 'curtain', foil: 'gold', ink: '#1F3F5B', soft: '#56718A', zone: [44, 89.5], pad: 14, seal: 'navy', tone: 'light', base: '#C3D7E1', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#FFE7A6'] },
  { id: 'salsal', ar: 'لوحة صلصال', en: 'Plasticine Rainbow', occ: ['sebou', 'bday'], style: 'eg', opener: 'ribbon', foil: 'none', ink: '#1D5280', soft: '#4C7690', zone: [20, 55], seal: 'blush', tone: 'light', base: '#BFE6F1', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#E2483D', '#F9CF3E', '#67B95E', '#369FD3', '#8A63B8'] },
  { id: 'sarawat', ar: 'جبال السروات', en: 'Sarawat Mountains', occ: ['wedding', 'sebou'], style: 'sa', opener: 'seal', foil: 'gold', ink: '#1B4548', soft: '#5B7677', zone: [9, 53], seal: 'gold', tone: 'light', base: '#D5E2E0', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#E9C46A', '#F6E3A8'] },
  // fxin: the effect stays inside a circle (centre x %, centre y %, radius in % of the card's width); ts: all the text a
  // little smaller, about its own middle; bal: the line above the names splits evenly when it takes two lines
  { id: 'snowglobe', ar: 'كورة التلج', en: 'Cairo Snow Globe', occ: ['gather', 'bday'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#FFF6E4', soft: '#D9E4F6', zone: [22.5, 51.5], pad: 18, ts: 0.92, bal: true, seal: 'navy', tone: 'dark', base: '#22140D', look: 'classic', fx: 'snow', fxc: ['#FFFFFF'], fxin: [50, 42.75, 38.6], music: 'dream' },
  { id: 'liquidgold', ar: 'ذهب سايل', en: 'Liquid Gold', occ: ['grad', 'engage'], style: 'ae', opener: 'seal', foil: 'gold', ink: '#3B2C18', soft: '#7C6B52', zone: [25, 75], pad: 18, bal: true, seal: 'gold', tone: 'light', base: '#E6DCCD', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'jalwa', ar: 'الجلوة', en: 'The Jalwa Cloth', occ: ['henna', 'katb'], style: 'kw', opener: 'curtain', foil: 'gold', ink: '#0E4A34', soft: '#6B6650', zone: [43, 89], pad: 13, ts: 0.95, bal: true, seal: 'gold', tone: 'light', base: '#F2E2CC', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#D8486F', '#F3B4C1', '#FFFFFF'] },
  { id: 'desertrose', ar: 'وردة الصحراء', en: 'Desert Rose', occ: ['engage', 'sebou'], style: 'sa', opener: 'seal', foil: 'rose', ink: '#4E2A26', soft: '#7A5A5C', zone: [11, 56], seal: 'blush', tone: 'light', base: '#E7BE9C', look: 'classic', fx: 'sparkle', fxc: ['#FFE7C2', '#FFFFFF'] },
  { id: 'sadaf', ar: 'صدف خان الخليلي', en: 'Khan el-Khalili Inlay', occ: ['wedding', 'gather'], style: 'eg', opener: 'door', foil: 'gold', ink: '#F6EAD3', soft: '#D9C9AE', zone: [22, 78], pad: 17, seal: 'gold', tone: 'dark', base: '#2A1810', look: 'classic', fx: 'sparkle', fxc: ['#FFF6E6', '#E6F2FF'] },
  { id: 'flamingo', ar: 'فلامنجو الخور', en: 'Khor Flamingos', occ: ['katb', 'henna'], style: 'ae', opener: 'ribbon', foil: 'none', ink: '#4E2342', soft: '#7E5873', zone: [9, 53], seal: 'blush', tone: 'light', base: '#E8CFE0', look: 'classic', fx: 'petals', fxc: ['#F6C1CB', '#FBE0E4', '#FFFFFF'] },
  { id: 'alexrain', ar: 'شتا اسكندرية', en: 'Alexandria Rain', occ: ['engage', 'gather'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#FFF3E2', soft: '#CAD3EA', zone: [14, 59], seal: 'navy', tone: 'dark', base: '#161B3C', look: 'classic', fx: 'rain', fxc: ['#DCE6FF', '#FFFFFF'], music: 'romance' },
  { id: 'rutab', ar: 'رطب ليوا', en: 'Liwa Dates', occ: ['grad', 'sebou'], style: 'ae', opener: 'door', foil: 'gold', ink: '#4A2512', soft: '#7A5238', zone: [56, 89], seal: 'gold', tone: 'light', base: '#F2C79A', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7B0', '#FFFFFF'] },
  { id: 'arousa', ar: 'عروسة المولد', en: 'The Sugar Bride', occ: ['henna', 'bday'], style: 'eg', opener: 'ribbon', foil: 'none', ink: '#6A1E44', soft: '#94526F', zone: [15, 53], seal: 'blush', tone: 'light', base: '#F2C6D4', look: 'classic', fx: 'confetti', fxc: ['#E8408A', '#2BB3B1', '#F0C75E', '#F59AAE'] },
  { id: 'tawwash', ar: 'لؤلؤ الطوّاش', en: "The Pearl Merchant", occ: ['wedding', 'katb'], style: 'kw', opener: 'ribbon', foil: 'gold', ink: '#FBF0DE', soft: '#E9CBC2', zone: [34, 79], seal: 'wine', tone: 'dark', base: '#6A0F1E', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#FFF1D6'] },
  { id: 'mamluk', ar: 'تذهيب مملوكي', en: 'Mamluk Illumination', occ: ['katb', 'grad'], style: 'eg', opener: 'door', foil: 'gold', ink: '#1E2F6E', soft: '#6B5434', zone: [32, 84], pad: 17, seal: 'navy', tone: 'light', base: '#1D3C8E', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#E9C46A', '#F6E3A8'] },
  { id: 'sanbuk', ar: 'مخطط السنبوك', en: 'Sambuk Blueprint', occ: ['grad', 'wedding'], style: 'ae', opener: 'seal', foil: 'silver', ink: '#F2F7FD', soft: '#BFD5EC', zone: [44, 89], seal: 'navy', tone: 'dark', base: '#1C4A82', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#FFFFFF', '#BFE0FF', '#FFD98A'] },
  { id: 'hekaya', ar: 'كتاب حكايات', en: 'Pop-up Storybook', occ: ['sebou', 'bday'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#FFF4DE', soft: '#D6CEEC', zone: [11, 46], pad: 15, seal: 'navy', tone: 'dark', base: '#1D2E63', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'nuqush', ar: 'نقوش حائل', en: 'Hail Rock Art', occ: ['gather', 'bday'], style: 'sa', opener: 'door', foil: 'none', ink: '#3A1F12', soft: '#6B4430', zone: [27, 65], pad: 16, seal: 'wine', tone: 'light', base: '#6E3A22', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE2B0', '#FFF6E6'] },
  { id: 'khayal', ar: 'خيال الظل', en: 'Shadow Play', occ: ['engage', 'henna'], style: 'eg', opener: 'curtain', foil: 'none', ink: '#3A140C', soft: '#7A4428', zone: [12, 58], pad: 12, seal: 'wine', tone: 'light', base: '#8E2A14', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFC98A'] },
  { id: 'fusayfisa', ar: 'فسيفساء إسكندرية', en: 'Alexandrian Mosaic', occ: ['wedding', 'katb'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#F4E9D3', soft: '#CDBDA2', zone: [38.5, 83.5], pad: 16, seal: 'gold', tone: 'dark', base: '#1B1D24', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#CFE3EE'] },
  { id: 'arfaj', ar: 'ربيع العرفج', en: 'Arfaj Spring', occ: ['sebou', 'engage'], style: 'kw', opener: 'ribbon', foil: 'none', ink: '#38412A', soft: '#71694C', zone: [21, 66], seal: 'blush', tone: 'light', base: '#F3EDE0', look: 'classic', fx: 'petals', fxc: ['#F2C230', '#FFFFFF', '#D2402F'] },
  { id: 'fayy', ar: 'فيّ النخل', en: 'Palm Shade', occ: ['grad', 'gather'], style: 'ae', opener: 'door', foil: 'none', ink: '#3A2416', soft: '#6E4A30', zone: [37, 70], pad: 18, seal: 'gold', tone: 'light', base: '#C9A27A', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE9C2', '#FFFFFF'] },
  { id: 'kairam', ar: 'سهرة كيرم', en: 'Carrom Night', occ: ['gather', 'bday'], style: 'sa', opener: 'door', foil: 'none', ink: '#2A1A10', soft: '#6B4A35', zone: [34.5, 65.5], pad: 18, bal: true, seal: 'wine', tone: 'light', base: '#5A1A14', look: 'classic', fx: 'confetti', fxc: ['#B21E2A', '#E9C46A', '#F1E9D9', '#5E9E4A'] },
  { id: 'qazayez', ar: 'قزايز العطر', en: 'Perfume Bottles', occ: ['henna', 'engage'], style: 'eg', opener: 'ribbon', foil: 'gold', ink: '#4A2338', soft: '#6A4656', zone: [10, 56], seal: 'blush', tone: 'light', base: '#E9D9C4', look: 'classic', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF', '#F8C8DC'] },
  { id: 'mahd', ar: 'دوّارة المهد', en: 'Felt Cradle Mobile', occ: ['sebou', 'bday'], style: 'ae', opener: 'ribbon', foil: 'gold', ink: '#3E4B63', soft: '#6E7787', zone: [52, 88], seal: 'blush', tone: 'light', base: '#F3E8DA', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#F6E3B0'] },
  { id: 'tawq', ar: 'طوق فرعوني', en: 'Pharaonic Collar', occ: ['wedding', 'katb'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#F6EBD6', soft: '#CDBFA4', zone: [10, 56], pad: 10, bal: true, seal: 'gold', tone: 'dark', base: '#141A33', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF'] },
  { id: 'anwar', ar: 'أنوار الرياض', en: 'Riyadh Lights', occ: ['grad', 'gather'], style: 'sa', opener: 'seal', foil: 'gold', ink: '#FBF3E2', soft: '#C9D3EA', zone: [9, 48], seal: 'navy', tone: 'dark', base: '#16235C', look: 'bigdate', font: 'modern', fx: 'sparkle', fxc: ['#FFE7A6', '#FFFFFF', '#FFC978'] },
  { id: 'quill', ar: 'ورق مبروم', en: 'Quilled Paper', occ: ['henna', 'engage'], style: 'eg', opener: 'ribbon', foil: 'none', ink: '#5A1E22', soft: '#86584A', zone: [33, 81], seal: 'blush', tone: 'light', base: '#F3EAD8', look: 'classic', fx: 'petals', fxc: ['#C8877F', '#BC6131', '#CF9C2D'] },
  { id: 'jacaranda', ar: 'تحت الجاكرندا', en: 'Under the Jacaranda', occ: ['wedding', 'engage'], style: 'eg', opener: 'seal', foil: 'none', ink: '#3D2453', soft: '#6F6283', zone: [30, 75], pad: 11, seal: 'blush', tone: 'light', base: '#B9A3E3', look: 'classic', fx: 'petals', fxc: ['#B9A3E3', '#8E6CC9', '#E3D8F5'] },
  { id: 'rumman', ar: 'رمّان وخوص', en: 'Pomegranates & Palm Weave', occ: ['katb', 'henna'], style: 'ae', opener: 'seal', foil: 'gold', ink: '#4A1418', soft: '#7A4E3C', zone: [10.5, 55], seal: 'wine', tone: 'light', base: '#8A1C26', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#E0341C', '#B51F36', '#F6E7D0'] },
  { id: 'marakeb', ar: 'مراكب ورق', en: 'Paper Boats', occ: ['sebou', 'grad'], style: 'kw', opener: 'ribbon', foil: 'none', ink: '#1F3E4A', soft: '#5E7480', zone: [12, 54], seal: 'navy', tone: 'light', base: '#F4DEC8', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#FFE3A6'] },
  { id: 'ebru', ar: 'رسم على المية', en: 'Painting on Water', occ: ['wedding', 'grad'], style: 'eg', opener: 'seal', foil: 'gold', ink: '#232D52', soft: '#51658A', zone: [9, 55], seal: 'navy', tone: 'light', base: '#25366A', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#9C2430', '#D2A247', '#2E5089'] },
  { id: 'disco', ar: 'ديسكو الطعوس', en: 'Disco Dunes', occ: ['bday', 'gather'], style: 'ae', opener: 'ribbon', foil: 'none', ink: '#3A1838', soft: '#7A4E68', zone: [11, 47], seal: 'blush', tone: 'light', base: '#E7A57E', look: 'modern', font: 'modern', fx: 'sparkle', fxc: ['#FFF6E8', '#FFD98A', '#D9C8F2'] },
  { id: 'kadi', ar: 'حنّاء وكادي', en: 'Henna & Kadi', occ: ['katb', 'henna'], style: 'sa', opener: 'seal', foil: 'none', ink: '#F6F1E4', soft: '#B9CFE0', zone: [22, 68], pad: 16, seal: 'navy', tone: 'dark', base: '#173A72', look: 'classic', font: 'naskh', fx: 'petals', fxc: ['#FFFFFF', '#D9E6F2', '#B9CFE0'] },
  { id: 'saif', ar: 'كنوز السيف', en: 'Shore Treasures', occ: ['engage', 'sebou'], style: 'kw', opener: 'seal', foil: 'none', ink: '#1E4650', soft: '#557379', zone: [31, 79], seal: 'navy', tone: 'light', base: '#DCD5C9', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#CFEAE3', '#F6D2BC'] },
  { id: 'oud', ar: 'عود الطرب', en: 'The Oud', occ: ['katb', 'wedding'], style: 'eg', opener: 'curtain', foil: 'gold', ink: '#F7E8C9', soft: '#DCC29A', zone: [9, 54], seal: 'wine', tone: 'dark', base: '#2A0B0C', look: 'classic', fx: 'rise', fxc: ['#FFD58F', '#FFE9C2'], music: 'sharqi' },
  { id: 'badges', ar: 'بادجات مطرّزة', en: 'Embroidered Patches', occ: ['bday', 'grad'], style: 'sa', opener: 'ribbon', foil: 'none', ink: '#FBF4E6', soft: '#EBC27A', zone: [33, 69], pad: 14, seal: 'navy', tone: 'dark', base: '#2B4675', look: 'modern', font: 'modern', fx: 'confetti', fxc: ['#F2B33D', '#EE7FA3', '#2BA6A0', '#FBF4E6'] },
  { id: 'nol', ar: 'نول القرية', en: 'Village Loom', occ: ['sebou', 'gather'], style: 'eg', opener: 'door', foil: 'none', ink: '#2A3159', soft: '#6E4B2E', zone: [30, 68], pad: 16, bal: true, seal: 'wine', tone: 'light', base: '#EBE1C8', look: 'classic', fx: 'petals', fxc: ['#547B39', '#99AC53', '#B0392A', '#E6A630'] },
  { id: 'duff', ar: 'دفوف وجمر', en: 'Drums & Embers', occ: ['henna', 'engage'], style: 'gulf', opener: 'curtain', foil: 'gold', ink: '#F7E8C9', soft: '#DCC29A', zone: [11, 57], seal: 'wine', tone: 'dark', base: '#2A1020', look: 'classic', font: 'naskh', fx: 'rise', fxc: ['#FFB866', '#FFD9A0'], music: 'zaffa' },
  { id: 'dhikra', ar: 'حبل الذكريات', en: 'Memory String', occ: ['grad', 'bday'], style: 'eg', opener: 'ribbon', foil: 'none', ink: '#3A2A20', soft: '#7A5E48', zone: [32, 70], seal: 'wine', tone: 'light', base: '#EFE6D9', look: 'modern', font: 'modern', fx: 'sparkle', fxc: ['#FFD27A', '#FFE7B0', '#F6B04E'] },
  { id: 'siwa', ar: 'ملح سيوة', en: 'Siwa Salt Lakes', occ: ['wedding', 'katb'], style: 'eg', opener: 'seal', foil: 'none', ink: '#1C4350', soft: '#566A7E', zone: [11, 56], seal: 'navy', tone: 'light', base: '#CFCBE0', look: 'classic', fx: 'sparkle', fxc: ['#FFFFFF', '#CFF3EE', '#FFE4D0'] },
  { id: 'raml', ar: 'رسم بالرمل', en: 'Sand Art', occ: ['engage', 'henna'], style: 'sa', opener: 'curtain', foil: 'none', ink: '#3A2212', soft: '#7A5232', zone: [27.5, 72], seal: 'gold', tone: 'light', base: '#EEDDB0', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#E8B04A', '#F6D58A', '#FFF1C9'] },
  { id: 'bahr', ar: 'الموج المضيء', en: 'Glowing Surf', occ: ['bday', 'gather'], style: 'gulf', opener: 'curtain', foil: 'silver', ink: '#F2F7FF', soft: '#B7C6DD', zone: [60, 92], pad: 16, bal: true, seal: 'navy', tone: 'dark', base: '#0A1224', look: 'modern', font: 'modern', fx: 'sparkle', fxc: ['#7FE8FF', '#CFF6FF', '#FFFFFF'], music: 'dream' },
  { id: 'ghiya', ar: 'حمام الغيّة', en: 'Rooftop Pigeons', occ: ['engage', 'grad'], style: 'eg', opener: 'seal', foil: 'none', ink: '#4A2830', soft: '#7C5A52', zone: [11, 55], seal: 'wine', tone: 'light', base: '#E8B884', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFD27A', '#FFE8B8', '#F4B060'], music: 'waltz' },
  { id: 'sharar', ar: 'شرار الفرح', en: 'Sparkler Night', occ: ['wedding', 'grad'], style: 'kw', opener: 'door', foil: 'gold', ink: '#FBF0DA', soft: '#E6CC94', zone: [24, 70], pad: 15, bal: true, seal: 'gold', tone: 'dark', base: '#0C1233', look: 'classic', font: 'naskh', fx: 'sparkle', fxc: ['#FFE7A6', '#FFD27A', '#FFFFFF'], music: 'zaffa' },
  { id: 'hadaya', ar: 'هدايا وشرايط', en: 'Gifts & Ribbons', occ: ['bday', 'katb'], style: 'ae', opener: 'ribbon', foil: 'none', ink: '#3E2430', soft: '#86646A', zone: [10, 54], bal: true, seal: 'blush', tone: 'light', base: '#F1E4DA', look: 'modern', fx: 'confetti', fxc: ['#D9B36A', '#F3DDA6', '#E8B4AE'] }
];

export const OPENERS = [
  { id: 'curtain', ar: 'ستارة مخمل', en: 'Velvet curtain' },
  { id: 'seal', ar: 'ظرف وختم', en: 'Envelope & seal' },
  { id: 'door', ar: 'باب خشب', en: 'Carved doors' },
  { id: 'ribbon', ar: 'شريطة هدية', en: 'Gift ribbon' },
  { id: 'none', ar: 'من غير فتحة', en: 'No opening' }
];

// Original instrumentals made for Talla (no rights issues).
export const MUSIC = [
  { id: 'romance', ar: 'سهرة رومانسية', note: 'بيانو وكمنجات' },
  { id: 'tarab', ar: 'طرب زمان', note: 'تخت شرقي على طريقة الزمن الجميل' },
  { id: 'waltz', ar: 'فالس السينما', note: 'أكورديون وكمنجات زي أفلام الأبيض وأسود' },
  { id: 'sharqi', ar: 'شرقي هادي', note: 'عود وقانون ورق' },
  { id: 'zaffa', ar: 'زفّة فرحانة', note: 'طبلة وأورج' },
  { id: 'dream', ar: 'حلم', note: 'صندوق موسيقى' },
  { id: 'none', ar: 'من غير موسيقى', note: '' }
];
export const musicFor = (occ) => ({ wedding: 'romance', engage: 'waltz', katb: 'tarab', henna: 'zaffa', sebou: 'dream', bday: 'dream', grad: 'zaffa', gather: 'sharqi' }[occ] || 'romance');
// background music that suits a design: Gulf and Egyptian designs get oud and qanun, kids' designs a music box
export function musicForDesign(d, occ) {
  if (!d) return musicFor(occ);
  if (d.music) return d.music;
  const st = d.style || 'intl';
  if (occ === 'sebou') return 'dream';
  if (occ === 'bday') return ['neon', 'confetti_noir', 'marble_black'].includes(d.id) ? 'zaffa' : 'dream';
  if (occ === 'grad' || occ === 'henna') return 'zaffa';
  if (st === 'eg') return occ === 'engage' ? 'waltz' : occ === 'gather' ? 'sharqi' : 'tarab';
  if (st !== 'intl') return occ === 'engage' ? 'waltz' : 'sharqi';
  return musicFor(occ);
}
export const musicUrl = (id) => (id && id !== 'none' ? `/assets/music/${id}.mp3` : '');

export const FAQ_IDEAS = [
  ['الدريس كود إيه؟', 'سواريه'],
  ['فيه مكان للعربيات؟', 'أيوه، فيه جراج قدام القاعة'],
  ['ينفع أجيب الأطفال؟', 'الأطفال منورين'],
  ['الدخول الساعة كام؟', ''],
  ['أوصل للمكان إزاي؟', '']
];

export const designById = (id) => DESIGNS.find((d) => d.id === id) || DESIGNS[0];
export const occById = (id) => OCCASIONS.find((o) => o.id === id) || OCCASIONS[0];
// design styles: Egyptian, Saudi, Kuwaiti, Emirati, pan-Gulf (shown under all three) and classic
export const STYLES = [['all', 'الكل'], ['eg', 'مصري'], ['sa', 'سعودي'], ['kw', 'كويتي'], ['ae', 'إماراتي'], ['intl', 'كلاسيك']];
const GULF_STYLES = ['sa', 'kw', 'ae'];
export const styleOf = (d) => d.style || 'intl';
export const styleOk = (d, st) => !st || st === 'all' || styleOf(d) === st || (styleOf(d) === 'gulf' && GULF_STYLES.includes(st));
// the visitor's own style first: market page, then time zone
export function homeStyle() {
  let c = '';
  try {
    c = (document.body.dataset.market || '').toUpperCase();
    if (!c) c = { 'Africa/Cairo': 'EG', 'Asia/Riyadh': 'SA', 'Asia/Kuwait': 'KW', 'Asia/Dubai': 'AE', 'Asia/Qatar': 'QA', 'Asia/Muscat': 'OM', 'Asia/Bahrain': 'BH' }[Intl.DateTimeFormat().resolvedOptions().timeZone] || '';
  } catch (e) { /* no document */ }
  return { EG: 'eg', SA: 'sa', KW: 'kw', AE: 'ae', QA: 'gulf', OM: 'gulf', BH: 'gulf' }[c] || '';
}
export const designsFor = (occ, st = 'all', col = '') => {
  const home = homeStyle();
  const rank = (d) => {
    const x = styleOf(d);
    if (!home) return x === 'intl' ? 0 : 1;
    if (x === home) return 0;
    if (home === 'eg') return x === 'intl' ? 1 : 2;
    if (x === 'gulf' || (home === 'gulf' && GULF_STYLES.includes(x))) return 1;
    if (GULF_STYLES.includes(x)) return 2;
    return x === 'intl' ? 3 : 4;
  };
  return DESIGNS.filter((d) => !HIDDEN.has(d.id) && d.occ.includes(occ) && styleOk(d, st) && colorOk(d, col)).map((d, i) => [d, rank(d), i]).sort((a, b) => a[1] - b[1] || a[2] - b[2]).map((x) => x[0]);
};
export const stylesFor = (occ) => STYLES.filter(([k]) => k === 'all' || DESIGNS.some((d) => !HIDDEN.has(d.id) && d.occ.includes(occ) && styleOk(d, k)));

// colour families for the colour filter: measured from each design's artwork (source/art/palette.py writes palette.js)
export const COLORS = [
  { key: 'white', ar: 'أبيض وعاجي', c: '#F6F0E2' },
  { key: 'beige', ar: 'بيج ودهبي', c: '#D8B474' },
  { key: 'pink', ar: 'وردي', c: '#F2A2BC' },
  { key: 'red', ar: 'أحمر ونبيتي', c: '#A3182F' },
  { key: 'blue', ar: 'أزرق ولبني', c: '#4A7FC1' },
  { key: 'green', ar: 'أخضر', c: '#2F8A5C' },
  { key: 'purple', ar: 'بنفسجي وموف', c: '#9673C9' },
  { key: 'dark', ar: 'غامق', c: '#17151F' },
  { key: 'multi', ar: 'ملوّن', c: 'multi' }
];
// a design added from /admin has no measured palette: its card colour and tone stand in
function baseColors(d) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(d.base || '').trim());
  if (!m) return [d.tone === 'dark' ? 'dark' : 'white'];
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b);
  const mn = Math.min(r, g, b);
  const l = (mx + mn) / 2;
  const dl = mx - mn;
  const s = mx ? dl / mx : 0;
  let h = 0;
  if (dl) h = mx === r ? 60 * (((g - b) / dl + 6) % 6) : mx === g ? 60 * ((b - r) / dl + 2) : 60 * ((r - g) / dl + 4);
  const out = d.tone === 'dark' || l < 0.2 ? ['dark'] : [];
  if (l > 0.86 && s < 0.16) return [...out, 'white'];
  if (s < 0.12 || l < 0.1) return out.length ? out : [l > 0.6 ? 'white' : 'dark'];
  const fam = h >= 345 || h < 15 ? (l > 0.62 ? 'pink' : 'red') : h < 72 ? 'beige' : h < 170 ? 'green' : h < 245 ? 'blue' : h < 300 ? 'purple' : l > 0.45 ? 'pink' : h >= 330 ? 'red' : 'purple';
  return [...out, fam];
}
export const colorsOf = (d) => (d && d.img ? baseColors(d) : (d && PALETTE[d.id]) || baseColors(d || {}));
export const colorOk = (d, c) => !c || c === 'all' || colorsOf(d).includes(c);
export const colorsFor = (occ, st = 'all') => COLORS.filter((c) => DESIGNS.some((d) => !HIDDEN.has(d.id) && d.occ.includes(occ) && styleOk(d, st) && colorsOf(d).includes(c.key)));
// «١٢ تصميم»: Arabic counting (one, two, 3 to 10, 11 and up)
export const designCount = (n) => (n === 1 ? 'تصميم واحد' : n === 2 ? 'تصميمين' : n >= 3 && n <= 10 ? `${arNum(n)} تصاميم` : `${arNum(n)} تصميم`);

export const artOf = (d, small) => (d && d.img ? (d.local ? d.img : d.img + (small ? '&s=1' : '')) : `/assets/art/${d ? d.id : 'velvet'}${small ? '-sm' : ''}.jpg`);
export const ART = (id, small) => artOf(DESIGNS.find((x) => x.id === id) || { id }, small);

/* designs added or hidden from /admin */
export let HIDDEN = new Set();
let dzP = null;
export function loadDesigns() {
  if (dzP) return dzP;
  dzP = fetch('/api/t?a=designs').then((r) => (r.ok ? r.json() : null)).then((j) => {
    if (!j) return false;
    HIDDEN = new Set(j.hidden || []);
    for (const c of j.custom || []) { const i = DESIGNS.findIndex((d) => d.id === c.id); if (i >= 0) DESIGNS[i] = c; else DESIGNS.push(c); }
    return true;
  }).catch(() => false);
  return dzP;
}

const AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';
export const arNum = (v) => String(v).replace(/\d/g, (c) => AR_DIGITS[+c]);
const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
const DAYS = ['الأحد', 'الاتنين', 'التلات', 'الأربع', 'الخميس', 'الجمعة', 'السبت'];
const MONTHS_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const DAYS_EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

// the date split up for poster-style designs: big day number plus weekday and month
export function dateParts(iso, lang = 'ar') {
  if (!iso) return null;
  const [y, m, d] = iso.split('-').map(Number);
  const wd = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return lang === 'en' ? { day: String(d), wd: DAYS_EN[wd], my: `${MONTHS_EN[m - 1]} ${y}` } : { day: arNum(d), wd: DAYS[wd], my: `${MONTHS[m - 1]} ${arNum(y)}` };
}
export function fmtDate(iso, lang = 'ar') {
  if (!iso) return '';
  const [y, m, d] = iso.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  const wd = dt.getUTCDay();
  if (lang === 'en') return `${DAYS_EN[wd]}, ${MONTHS_EN[m - 1]} ${d}, ${y}`;
  return `${DAYS[wd]} ${arNum(d)} ${MONTHS[m - 1]} ${arNum(y)}`;
}

// the event counts as over 8 hours after the start of its last party (weddings run late into the night);
// one that was postponed or cancelled never took place
export function eventOver(d, now = Date.now()) {
  if (!d || !d.date || (d.news && d.news.k !== 'moved')) return false;
  const parts = [[d.date, d.time]];
  if (d.split && d.split.date) parts.push([d.split.date, d.split.time || d.time]);
  const starts = parts.map(([dt, tm]) => new Date(`${dt}T${tm || '20:00'}:00`).getTime()).filter((n) => !Number.isNaN(n));
  return starts.length > 0 && now > Math.max(...starts) + 8 * 36e5;
}

export function fmtTime(t, lang = 'ar') {
  if (!t) return '';
  let [h, mi] = t.split(':').map(Number);
  const pm = h >= 12;
  const h12 = ((h + 11) % 12) + 1;
  if (lang === 'en') return `${h12}:${String(mi).padStart(2, '0')} ${pm ? 'PM' : 'AM'}`;
  const part = h < 5 ? 'بالليل' : h < 12 ? 'الصبح' : h < 15 ? 'الضهر' : h < 18 ? 'العصر' : 'بالليل';
  return `الساعة ${arNum(h12)}${mi ? ':' + arNum(String(mi).padStart(2, '0')) : ''} ${part}`;
}
