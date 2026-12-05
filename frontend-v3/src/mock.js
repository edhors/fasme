export const MOCK_DOCS = [
  { id: 'annual-tax-report-2023', name: 'Annual_Tax_Report_2023.pdf', dept: 'finance', status: 'Indexed', added: '2026-11-15' },
  { id: 'sop-operations', name: 'Standard_Operating_Procedures.pdf', dept: 'operations', status: 'Indexed', added: '2026-10-20' },
  { id: 'market-expansion-q4', name: 'Market_Expansion_Strategy_Q4.docx', dept: 'strategy', status: 'Pending', added: '2026-11-19' },
  { id: 'internal-audit-v2', name: 'Internal_Audit_v2.docx', dept: 'compliance', status: 'Failed', added: '2026-11-18' },
]

export const MOCK_USERS = [
  { id: 1, name: 'Sara Al Mansoori', nameAr: 'سارة المنصوري', email: 's.almansoori@company.ae', group: 'Finance', groupAr: 'المالية', access: true, active: '2 min', activeAr: 'قبل دقيقتين' },
  { id: 2, name: 'Ahmed Al Hosani', nameAr: 'أحمد الحوسني', email: 'a.alhosani@company.ae', group: 'Operations', groupAr: 'العمليات', access: true, active: '1 h', activeAr: 'قبل ساعة' },
  { id: 3, name: 'Layla Al Qasimi', nameAr: 'ليلى القاسمي', email: 'l.alqasimi@company.ae', group: 'Marketing', groupAr: 'التسويق', access: false, active: '2 d', activeAr: 'قبل يومين' },
  { id: 4, name: 'Mohammed Al Fasi', nameAr: 'محمد الفاسي', email: 'm.alfasi@company.ae', group: 'Legal', groupAr: 'الشؤون القانونية', access: true, active: 'Now', activeAr: 'الآن' },
]

export const MOCK_LOGS = [
  { id: 1, time: '14:45', status: 'Pending', job: 'Market_Expansion_Strategy_Q4.docx', detail: { en: 'Splitting the document into passages', ar: 'تقسيم المستند إلى فقرات' } },
  { id: 2, time: '14:30', status: 'Indexed', job: 'Annual_Tax_Report_2023.pdf', detail: { en: '42 pages read, 118 passages stored', ar: 'قراءة 42 صفحة وتخزين 118 فقرة' } },
  { id: 3, time: '12:20', status: 'Failed', job: 'Internal_Audit_v2.docx', detail: { en: 'Could not read the file. Check it is not password protected.', ar: 'تعذرت قراءة الملف. تأكد من أنه غير محمي بكلمة مرور.' } },
]

export const MOCK_ANSWER = {
  en: {
    text: 'The 2023 Annual Tax Report shows ==a 15% rise in operational efficiency==[1]. Most of the gain came from ==the Project Zenith tax restructuring policy, introduced in Q3==[2].',
    sources: [
      { name: 'Annual_Tax_Report_2023.pdf', section: 'Executive Summary', score: 0.98, hit: 'Operational efficiency improved 15% year on year', excerpt: 'Operational efficiency improved 15% year on year, measured against the 2022 baseline across all three business units.' },
      { name: 'Policy_Changes_Q3.pdf', section: 'Taxation Strategy', score: 0.82, hit: 'moves provisional payments to a quarterly schedule', excerpt: 'Project Zenith consolidates intercompany filings and moves provisional payments to a quarterly schedule, effective Q3.' },
    ],
  },
  ar: {
    text: 'يُظهر تقرير الضرائب السنوي 2023 ==ارتفاعًا بنسبة 15% في الكفاءة التشغيلية==[1]. جاء معظم هذا الارتفاع من ==سياسة إعادة هيكلة الضرائب «مشروع زينيث» التي بدأ تطبيقها في الربع الثالث==[2].',
    sources: [
      { name: 'Annual_Tax_Report_2023.pdf', section: 'الملخص التنفيذي', score: 0.98, hit: 'تحسنت الكفاءة التشغيلية بنسبة 15% على أساس سنوي', excerpt: 'تحسنت الكفاءة التشغيلية بنسبة 15% على أساس سنوي، مقارنة بخط الأساس لعام 2022 في وحدات الأعمال الثلاث.' },
      { name: 'Policy_Changes_Q3.pdf', section: 'استراتيجية الضرائب', score: 0.82, hit: 'يحوّل الدفعات المبدئية إلى جدول ربع سنوي', excerpt: 'يدمج مشروع زينيث الإقرارات بين الشركات ويحوّل الدفعات المبدئية إلى جدول ربع سنوي ابتداءً من الربع الثالث.' },
    ],
  },
}
