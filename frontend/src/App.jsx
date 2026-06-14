import React, { useState, useEffect, useRef } from 'react';
import { 
  Shield, 
  Upload, 
  Users as UsersIcon, 
  FileText, 
  LogOut, 
  ChevronDown, 
  ChevronUp, 
  MoreVertical, 
  Trash2, 
  CheckCircle2, 
  Clock, 
  AlertCircle,
  Search,
  Plus,
  ArrowRight,
  Sparkles,
  Command,
  LayoutDashboard,
  MessageCircle,
  Activity,
  User,
  ExternalLink,
  Lock,
  Mail,
  Fingerprint,
  Languages
} from 'lucide-react';

// --- Translations ---
const TRANSLATIONS = {
  en: {
    welcome: "Welcome back, Omar. I've synced with the latest internal documents. How can I assist you today?",
    placeholder: "Query internal knowledge...",
    staff: "Staff",
    admin: "Admin",
    administrator: "Administrator",
    documents: "Documents",
    users: "User Access",
    logs: "System Logs",
    import: "Import File",
    search: "Search team...",
    loginTitle: "FASME Access",
    loginSubtitle: "Internal Knowledge Assistant for Enterprises",
    signIn: "Sign In to System",
    emailPlaceholder: "Employee Email",
    passPlaceholder: "Password",
    botResponse: "According to the **2023 Annual Tax Report**, the company realized a **15% increase** in operational efficiency. This was primarily driven by the 'Project Zenith' tax restructuring policy implemented in Q3.",
    sourcesFound: "Supporting Documents",
    section: "Section",
    match: "Match",
    logout: "Log Out"
  },
  ar: {
    welcome: "مرحباً بك مجدداً، عمر. لقد قمت بمزامنة أحدث المستندات الداخلية. كيف يمكنني مساعدتك اليوم؟",
    placeholder: "استعلم عن المعرفة الداخلية...",
    staff: "الموظفين",
    admin: "المسؤول",
    administrator: "مدير النظام",
    documents: "المستندات",
    users: "صلاحيات الوصول",
    logs: "سجلات النظام",
    import: "استيراد ملف",
    search: "بحث عن فريق...",
    loginTitle: "دخول FASME",
    loginSubtitle: "مساعد المعرفة الداخلي للمؤسسات",
    signIn: "تسجيل الدخول للنظام",
    emailPlaceholder: "البريد الإلكتروني للموظف",
    passPlaceholder: "كلمة المرور",
    botResponse: "بناءً على **تقرير الضرائب السنوي 2023**، حققت الشركة زيادة بنسبة **15%** في الكفاءة التشغيلية. يعود ذلك بشكل أساسي إلى سياسة 'مشروع زينيث' التي تم تنفيذها في الربع الثالث.",
    sourcesFound: "المستندات الداعمة",
    section: "القسم",
    match: "مطابقة",
    logout: "تسجيل الخروج"
  }
};

// --- Mock Data ---
const MOCK_DOCUMENTS = [
  { id: 1, name: 'Annual_Tax_Report_2023.pdf', group: 'Finance', status: 'Indexed', date: '2023-11-15', size: '2.4 MB' },
  { id: 2, name: 'Standard_Operating_Procedures.pdf', group: 'Operations', status: 'Indexed', date: '2023-10-20', size: '1.1 MB' },
  { id: 3, name: 'Market_Expansion_Strategy_Q4.docx', group: 'Strategy', status: 'Pending', date: '2023-12-01', size: '850 KB' },
  { id: 4, name: 'Internal_Audit_v2.xlsx', group: 'Compliance', status: 'Failed', date: '2023-11-30', size: '4.2 MB' },
];

const MOCK_USERS = [
  { id: 1, name: 'سارة المنصوري', email: 's.almansoori@company.ae', group: 'Finance', access: true, lastActive: '2 mins ago' },
  { id: 2, name: 'أحمد الحوسني', email: 'a.alhosani@company.ae', group: 'Operations', access: true, lastActive: '1 hour ago' },
  { id: 3, name: 'ليلى القاسمي', email: 'l.alqasimi@company.ae', group: 'Marketing', access: false, lastActive: '2 days ago' },
  { id: 4, name: 'محمد الفاسي', email: 'm.alfasi@company.ae', group: 'Legal', access: true, lastActive: 'Active now' },
];

const MOCK_LOGS = [
  { id: 1, timestamp: '14:45:12', job: 'Ingestion: Market_Strategy.docx', status: 'In Progress', detail: 'Chunking document...' },
  { id: 2, timestamp: '14:30:05', job: 'OCR: Annual_Tax_Report.pdf', status: 'Success', detail: 'Extracted 42 pages' },
  { id: 3, timestamp: '12:20:44', job: 'Indexing: Internal_Audit_v2.xlsx', status: 'Failed', detail: 'Token limit exceeded' },
];

// --- Main Application Component ---
export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [lang, setLang] = useState('en');
  const [role, setRole] = useState('Staff');
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [activeTab, setActiveTab] = useState('Documents');
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  
  const scrollRef = useRef(null);
  const t = TRANSLATIONS[lang];

  useEffect(() => {
    setMessages([{ 
      id: 1, 
      type: 'bot', 
      text: t.welcome,
      sources: []
    }]);
  }, [lang, isLoggedIn]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  const handleSendMessage = (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;

    const userMessage = { id: Date.now(), type: 'user', text: inputText };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setIsTyping(true);

    setTimeout(() => {
      setIsTyping(false);
      const botResponse = {
        id: Date.now() + 1,
        type: 'bot',
        text: t.botResponse,
        sources: [
          { name: 'Annual_Tax_Report_2023.pdf', section: 'Executive Summary', score: 0.98 },
          { name: 'Policy_Changes_Q3.pdf', section: 'Taxation Strategy', score: 0.82 }
        ]
      };
      setMessages(prev => [...prev, botResponse]);
    }, 1500);
  };

  if (!isLoggedIn) {
    return <LoginScreen onLogin={() => setIsLoggedIn(true)} lang={lang} setLang={setLang} t={t} />;
  }

  return (
    <div className={`flex flex-col h-screen w-full bg-[#F8FAFC] ${lang === 'ar' ? 'font-sans' : 'font-sans'}`} dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      {/* Top Bar */}
      <header className="h-16 border-b border-slate-200 flex items-center justify-between px-8 bg-white/80 backdrop-blur-md sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-[#1F3864] rounded-lg flex items-center justify-center shadow-lg shadow-blue-900/20 ring-1 ring-white/10">
            <Shield className="text-white w-5 h-5" />
          </div>
          <div>
            <span className="text-xl font-bold text-[#1F3864] tracking-tight flex items-center gap-1.5">
              FASME <span className="text-[10px] font-bold bg-blue-50 text-blue-600 px-1.5 py-0.5 rounded border border-blue-100 uppercase tracking-widest">Enterprise</span>
            </span>
          </div>
        </div>

        <div className="flex items-center gap-6">
          <div className="flex items-center bg-slate-100/80 p-1 rounded-xl ring-1 ring-slate-200">
            <button 
              onClick={() => setRole('Staff')}
              className={`flex items-center gap-2 px-5 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 ${role === 'Staff' ? 'bg-white text-[#1F3864] shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
            >
              <MessageCircle className="w-3.5 h-3.5" />
              {t.staff}
            </button>
            <button 
              onClick={() => setRole('Admin')}
              className={`flex items-center gap-2 px-5 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 ${role === 'Admin' ? 'bg-white text-[#1F3864] shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
            >
              <LayoutDashboard className="w-3.5 h-3.5" />
              {t.admin}
            </button>
          </div>

          <div className="flex items-center gap-4 pl-6 border-l border-slate-200">
             <button 
              onClick={() => setLang(lang === 'en' ? 'ar' : 'en')}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-slate-200 text-xs font-bold text-slate-600 hover:bg-slate-50 transition-all"
            >
              <Languages className="w-3.5 h-3.5" />
              {lang === 'en' ? 'العربية' : 'English'}
            </button>
            <div className={lang === 'ar' ? 'text-left' : 'text-right'}>
              <p className="text-sm font-bold text-slate-800">عمر الفهيم</p>
              <p className="text-[10px] text-blue-600 font-bold uppercase tracking-widest">{t.administrator}</p>
            </div>
            <button 
              onClick={() => setIsLoggedIn(false)}
              className="w-9 h-9 rounded-full bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-500 hover:bg-red-50 hover:text-red-600 transition-colors cursor-pointer group"
              title={t.logout}
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex overflow-hidden w-full relative">
        {role === 'Staff' ? (
          <StaffInterface 
            messages={messages} 
            inputText={inputText} 
            setInputText={setInputText} 
            onSend={handleSendMessage} 
            isTyping={isTyping}
            scrollRef={scrollRef}
            t={t}
            lang={lang}
          />
        ) : (
          <AdminInterface 
            activeTab={activeTab} 
            setActiveTab={setActiveTab} 
            isUploadModalOpen={isUploadModalOpen}
            setIsUploadModalOpen={setIsUploadModalOpen}
            t={t}
            lang={lang}
          />
        )}
      </main>
    </div>
  );
}

// --- Login Screen ---
function LoginScreen({ onLogin, lang, setLang, t }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setIsLoading(true);
    setTimeout(() => {
      setIsLoading(false);
      onLogin();
    }, 1500);
  };

  return (
    <div className="min-h-screen w-full flex bg-[#0F172A] items-center justify-center p-6 relative overflow-hidden" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      <div className="absolute top-4 right-8 z-50">
        <button 
          onClick={() => setLang(lang === 'en' ? 'ar' : 'en')}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-white text-xs font-bold hover:bg-white/10 transition-all backdrop-blur-md"
        >
          <Languages className="w-4 h-4" />
          {lang === 'en' ? 'العربية' : 'English'}
        </button>
      </div>

      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-blue-900/20 rounded-full blur-[120px] animate-pulse"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-[#1F3864]/30 rounded-full blur-[120px] animate-pulse delay-700"></div>

      <div className="w-full max-w-md relative z-10">
        <div className="bg-white rounded-[40px] shadow-2xl overflow-hidden ring-1 ring-white/10 animate-in zoom-in-95 duration-700">
          <div className="p-10 text-center bg-slate-50 border-b border-slate-100">
            <div className="w-16 h-16 bg-[#1F3864] rounded-2xl flex items-center justify-center shadow-2xl mx-auto mb-6 rotate-3">
              <Shield className="text-white w-8 h-8" />
            </div>
            <h1 className="text-3xl font-black text-slate-900 tracking-tight mb-2">{t.loginTitle}</h1>
            <p className="text-sm text-slate-500 font-medium">{t.loginSubtitle}</p>
          </div>

          <form onSubmit={handleSubmit} className="p-10 space-y-6">
            <div className="space-y-4">
              <div className="relative group">
                <Mail className={`absolute ${lang === 'ar' ? 'right-4' : 'left-4'} top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-[#1F3864] transition-colors`} />
                <input 
                  type="email" 
                  required
                  placeholder={t.emailPlaceholder}
                  className={`w-full ${lang === 'ar' ? 'pr-12 pl-4' : 'pl-12 pr-4'} py-4 bg-slate-50 border border-slate-200 rounded-2xl text-sm font-medium focus:outline-none focus:ring-4 focus:ring-blue-50 focus:border-[#1F3864] transition-all`}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              <div className="relative group">
                <Lock className={`absolute ${lang === 'ar' ? 'right-4' : 'left-4'} top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-[#1F3864] transition-colors`} />
                <input 
                  type="password" 
                  required
                  placeholder={t.passPlaceholder}
                  className={`w-full ${lang === 'ar' ? 'pr-12 pl-4' : 'pl-12 pr-4'} py-4 bg-slate-50 border border-slate-200 rounded-2xl text-sm font-medium focus:outline-none focus:ring-4 focus:ring-blue-50 focus:border-[#1F3864] transition-all`}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
            </div>

            <button 
              type="submit"
              disabled={isLoading}
              className="w-full bg-[#1F3864] text-white py-4 rounded-2xl font-black tracking-tight shadow-xl shadow-blue-900/20 hover:bg-[#162a4b] hover:-translate-y-0.5 transition-all active:scale-95 disabled:opacity-70 disabled:translate-y-0 flex items-center justify-center gap-3"
            >
              {isLoading ? (
                <>
                  <Activity className="w-5 h-5 animate-spin" />
                  Authenticating...
                </>
              ) : (
                <>
                  {t.signIn}
                  <ArrowRight className={`w-5 h-5 ${lang === 'ar' ? 'rotate-180' : ''}`} />
                </>
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

// --- Staff View ---
function StaffInterface({ messages, inputText, setInputText, onSend, isTyping, scrollRef, t, lang }) {
  return (
    <div className="flex-1 flex flex-col w-full bg-white relative">
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto w-full"
      >
        <div className="max-w-4xl mx-auto px-8 py-12 space-y-10">
          {messages.map((msg) => (
            <div key={msg.id} className={`flex ${msg.type === 'user' ? (lang === 'ar' ? 'justify-start' : 'justify-end') : (lang === 'ar' ? 'justify-end' : 'justify-start')} animate-in fade-in slide-in-from-bottom-2 duration-500`}>
              <div className={`${msg.type === 'user' ? 'max-w-[70%]' : 'w-full'}`}>
                <div className={`flex gap-5 ${msg.type === 'user' ? (lang === 'ar' ? '' : 'flex-row-reverse') : (lang === 'ar' ? 'flex-row-reverse' : '')}`}>
                  <div className={`w-9 h-9 rounded-xl shrink-0 flex items-center justify-center shadow-sm border ${
                    msg.type === 'bot' ? 'bg-[#1F3864] border-blue-900 text-white' : 'bg-slate-100 border-slate-200 text-slate-600'
                  }`}>
                    {msg.type === 'bot' ? <Shield className="w-5 h-5" /> : <User className="w-5 h-5" />}
                  </div>
                  <div className={`space-y-4 flex-1 ${msg.type === 'user' ? (lang === 'ar' ? 'text-left' : 'text-right') : (lang === 'ar' ? 'text-right' : 'text-left')}`}>
                    <div className={`inline-block text-left p-5 rounded-2xl border leading-relaxed text-[15px] ${
                      msg.type === 'user' 
                        ? 'bg-[#1F3864] text-white border-blue-900 shadow-md' 
                        : 'bg-slate-50/50 text-slate-800 border-slate-100'
                    }`} dir={lang === 'ar' ? 'rtl' : 'ltr'}>
                      {msg.text}
                    </div>
                    {msg.type === 'bot' && msg.sources.length > 0 && (
                      <div className="animate-in fade-in zoom-in-95 duration-700 delay-300">
                        <SourcePanel sources={msg.sources} t={t} lang={lang} />
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
          {isTyping && (
            <div className={`flex gap-5 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
              <div className="w-9 h-9 rounded-xl shrink-0 flex items-center justify-center bg-[#1F3864] border border-blue-900 text-white shadow-sm">
                <Shield className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5 px-5 py-4 bg-slate-50 border border-slate-100 rounded-2xl">
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"></span>
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce delay-100"></span>
                <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce delay-200"></span>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="p-8 bg-gradient-to-t from-white via-white to-transparent pt-12">
        <div className="max-w-4xl mx-auto">
          <form onSubmit={onSend} className="relative group">
            <div className="absolute -inset-1 bg-gradient-to-r from-[#1F3864] to-blue-600 rounded-2xl blur opacity-10 group-focus-within:opacity-25 transition duration-500"></div>
            <div className="relative flex items-center bg-white border border-slate-200 rounded-2xl shadow-sm focus-within:border-[#1F3864] focus-within:ring-4 focus-within:ring-blue-50 transition-all overflow-hidden">
              <div className={`px-4 text-slate-400 ${lang === 'ar' ? 'order-last' : 'order-first'}`}>
                <Command className="w-5 h-5" />
              </div>
              <input 
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={t.placeholder}
                className="w-full py-5 px-4 focus:outline-none text-[15px] font-medium placeholder:text-slate-400"
              />
              <div className={`pr-3 flex items-center gap-2 ${lang === 'ar' ? 'flex-row-reverse pl-3 pr-0' : ''}`}>
                <span className="text-[10px] font-bold text-slate-300 bg-slate-50 px-2 py-1 rounded border border-slate-200">ENTER</span>
                <button 
                  type="submit"
                  className="bg-[#1F3864] text-white p-3 rounded-xl hover:bg-[#162a4b] hover:shadow-lg transition-all active:scale-95 group-hover:translate-x-0.5"
                >
                  <ArrowRight className={`w-5 h-5 ${lang === 'ar' ? 'rotate-180' : ''}`} />
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

function SourcePanel({ sources, t, lang }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className={`max-w-md border border-slate-200 rounded-xl overflow-hidden bg-white shadow-sm ring-1 ring-slate-100 ${lang === 'ar' ? 'mr-0 ml-auto' : ''}`}>
      <button 
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-3 bg-slate-50/80 hover:bg-slate-50 transition-colors"
      >
        <div className={`flex items-center gap-2.5 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
          <div className="p-1 bg-white rounded border border-slate-200">
            <Sparkles className="w-3 h-3 text-blue-600" />
          </div>
          <span className="text-[11px] font-bold text-slate-600 uppercase tracking-wider">{sources.length} {t.sourcesFound}</span>
        </div>
        {isOpen ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
      </button>
      {isOpen && (
        <div className="p-4 space-y-3 bg-white border-t border-slate-100 text-left">
          {sources.map((source, idx) => (
            <div key={idx} className={`group flex items-start justify-between bg-slate-50/30 p-3 rounded-lg border border-transparent hover:border-slate-200 hover:bg-white transition-all cursor-pointer ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
              <div className={`space-y-1 ${lang === 'ar' ? 'text-right' : 'text-left'}`}>
                <div className={`flex items-center gap-2 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
                  <FileText className="w-3.5 h-3.5 text-blue-600" />
                  <p className="text-xs font-bold text-slate-700">{source.name}</p>
                </div>
                <p className="text-[10px] text-slate-500">{t.section}: <span className="font-medium text-slate-700">{source.section}</span></p>
              </div>
              <div className={`flex flex-col items-end gap-1.5 ${lang === 'ar' ? 'items-start' : 'items-end'}`}>
                <span className="text-[10px] font-bold text-blue-600">{Math.round(source.score * 100)}% {t.match}</span>
                <div className="w-20 h-1 bg-slate-100 rounded-full overflow-hidden">
                  <div className="h-full bg-blue-600 rounded-full" style={{ width: `${source.score * 100}%` }}></div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// --- Admin View ---
function AdminInterface({ activeTab, setActiveTab, isUploadModalOpen, setIsUploadModalOpen, t, lang }) {
  return (
    <div className="flex-1 flex w-full">
      {/* Sidebar Nav */}
      <aside className={`w-64 border-r border-slate-200 bg-white flex flex-col p-6 gap-8 ${lang === 'ar' ? 'border-r-0 border-l' : ''}`}>
        <div className="space-y-1">
          <h4 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest px-2 mb-4">Management</h4>
          <NavButton 
            active={activeTab === 'Documents'} 
            onClick={() => setActiveTab('Documents')} 
            icon={FileText} 
            label={t.documents} 
          />
          <NavButton 
            active={activeTab === 'Users'} 
            onClick={() => setActiveTab('Users')} 
            icon={UsersIcon} 
            label={t.users} 
          />
          <NavButton 
            active={activeTab === 'Indexing Status'} 
            onClick={() => setActiveTab('Indexing Status')} 
            icon={Clock} 
            label={t.logs} 
          />
        </div>
      </aside>

      {/* Admin Content Area */}
      <div className="flex-1 bg-slate-50/50 overflow-y-auto">
        <div className="p-10 max-w-6xl">
          {activeTab === 'Documents' && <DocumentsTab onUpload={() => setIsUploadModalOpen(true)} t={t} lang={lang} />}
          {activeTab === 'Users' && <UsersTab t={t} lang={lang} />}
          {activeTab === 'Indexing Status' && <IndexingTab t={t} lang={lang} />}
        </div>
      </div>

      {isUploadModalOpen && <UploadModal onClose={() => setIsUploadModalOpen(false)} t={t} lang={lang} />}
    </div>
  );
}

function NavButton({ active, onClick, icon: Icon, label }) {
  return (
    <button 
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-bold transition-all ${
        active 
          ? 'bg-[#1F3864] text-white shadow-lg shadow-blue-900/10' 
          : 'text-slate-500 hover:bg-slate-100 hover:text-slate-800'
      }`}
    >
      <Icon className="w-4 h-4" />
      {label}
    </button>
  );
}

function DocumentsTab({ onUpload, t, lang }) {
  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-left-4 duration-500">
      <div className="flex items-end justify-between">
        <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
          <h2 className="text-3xl font-black text-slate-900 tracking-tight">{t.documents}</h2>
          <p className="text-slate-500 mt-1 font-medium italic">Internal Knowledge Repository</p>
        </div>
        <button 
          onClick={onUpload}
          className="bg-[#1F3864] text-white px-6 py-3 rounded-xl flex items-center gap-2.5 text-sm font-bold hover:bg-[#162a4b] transition-all shadow-md active:scale-95"
        >
          <Plus className="w-5 h-5" />
          {t.import}
        </button>
      </div>

      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden ring-1 ring-slate-100">
        <table className="w-full text-left" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
          <thead>
            <tr className="bg-slate-50/50 border-b border-slate-200">
              <th className="px-8 py-5 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Document</th>
              <th className="px-8 py-5 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Scope</th>
              <th className="px-8 py-5 text-[10px] font-bold text-slate-400 uppercase tracking-widest">Status</th>
              <th className="px-8 py-5 text-[10px] font-bold text-slate-400 uppercase tracking-widest text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {MOCK_DOCUMENTS.map((doc) => (
              <tr key={doc.id} className="group hover:bg-slate-50/50 transition-colors">
                <td className="px-8 py-5">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-white border border-slate-200 rounded-xl flex items-center justify-center text-blue-600 group-hover:scale-110 transition-transform">
                      <FileText className="w-5 h-5" />
                    </div>
                    <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
                      <p className="text-sm font-bold text-slate-800">{doc.name}</p>
                      <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">{doc.size}</p>
                    </div>
                  </div>
                </td>
                <td className="px-8 py-5">
                  <span className="bg-slate-100 text-slate-600 px-2.5 py-1 rounded-lg text-[10px] font-bold border border-slate-200 uppercase tracking-wider">{doc.group}</span>
                </td>
                <td className="px-8 py-5">
                  <StatusBadge status={doc.status} />
                </td>
                <td className="px-8 py-5 text-right">
                  <button className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function StatusBadge({ status }) {
  const styles = {
    Indexed: 'bg-green-50 text-green-700 border-green-200 shadow-green-100/50',
    Pending: 'bg-amber-50 text-amber-700 border-amber-200 shadow-amber-100/50',
    Failed: 'bg-red-50 text-red-700 border-red-200 shadow-red-100/50',
  };

  const icons = {
    Indexed: CheckCircle2,
    Pending: Clock,
    Failed: AlertCircle,
  };

  const Icon = icons[status];

  return (
    <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-[10px] font-bold border shadow-sm ${styles[status]}`}>
      <Icon className="w-3.5 h-3.5" />
      {status.toUpperCase()}
    </span>
  );
}

function UsersTab({ t, lang }) {
  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-left-4 duration-500">
      <div className="flex items-end justify-between">
        <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
          <h2 className="text-3xl font-black text-slate-900 tracking-tight">{t.users}</h2>
          <p className="text-slate-500 mt-1 font-medium italic">Security Group Management</p>
        </div>
        <div className="relative group">
          <Search className={`absolute ${lang === 'ar' ? 'right-4' : 'left-4'} top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-blue-600 transition-colors`} />
          <input 
            type="text" 
            placeholder={t.search} 
            className={`py-3 bg-white border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-4 focus:ring-blue-50 focus:border-blue-300 w-64 transition-all ${lang === 'ar' ? 'pr-11 pl-4' : 'pl-11 pr-4'}`}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {MOCK_USERS.map((user) => (
          <div key={user.id} className={`group bg-white border border-slate-200 p-6 rounded-3xl flex items-center justify-between shadow-sm hover:shadow-xl hover:shadow-blue-900/5 hover:-translate-y-1 transition-all ring-1 ring-slate-100 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
            <div className={`flex items-center gap-5 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
              <div className="w-14 h-14 bg-gradient-to-br from-[#1F3864] to-blue-900 rounded-2xl flex items-center justify-center text-xl font-bold text-white shadow-lg">
                {user.name.split(' ').map(n => n[0]).join('')}
              </div>
              <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
                <h3 className="font-black text-slate-800 tracking-tight">{user.name}</h3>
                <p className="text-xs text-slate-400 font-bold uppercase tracking-wider mt-0.5">{user.group} Group</p>
              </div>
            </div>
            <div className={`flex items-center gap-6 ${lang === 'ar' ? 'flex-row-reverse' : ''}`}>
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" checked={user.access} className="sr-only peer" onChange={() => {}} />
                <div className="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600 shadow-inner"></div>
              </label>
              <button className="text-slate-300 hover:text-slate-600 transition-colors p-2 hover:bg-slate-50 rounded-xl">
                <MoreVertical className="w-5 h-5" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function IndexingTab({ t, lang }) {
  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-left-4 duration-500 text-left">
       <div className="flex items-end justify-between">
        <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
          <h2 className="text-3xl font-black text-slate-900 tracking-tight">{t.logs}</h2>
          <p className="text-slate-500 mt-1 font-medium italic">Engine Telemetry & Process Logs</p>
        </div>
      </div>

      <div className="bg-[#0F172A] rounded-3xl overflow-hidden border border-slate-800 shadow-2xl ring-4 ring-slate-900/5" dir="ltr">
        <div className="px-6 py-4 bg-slate-800/30 border-b border-white/5 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex gap-1.5">
              <div className="w-3 h-3 rounded-full bg-red-500/50"></div>
              <div className="w-3 h-3 rounded-full bg-amber-500/50"></div>
              <div className="w-3 h-3 rounded-full bg-green-500/50"></div>
            </div>
            <span className="text-[10px] font-bold text-slate-500 ml-4 uppercase tracking-[0.2em]">Ingestion Engine / Session-4421</span>
          </div>
        </div>
        <div className="p-8 space-y-4 font-mono text-[13px] leading-relaxed max-h-[400px] overflow-y-auto">
          {MOCK_LOGS.map((log) => (
            <div key={log.id} className="flex gap-6 group">
              <span className="text-slate-600 shrink-0 font-bold">[{log.timestamp}]</span>
              <span className={`font-black tracking-widest ${
                log.status === 'Success' ? 'text-green-500' : 
                log.status === 'Failed' ? 'text-red-500' : 'text-amber-500'
              }`}>{log.status.toUpperCase()}</span>
              <div className="space-y-1">
                <p className="text-slate-200 font-bold">{log.job}</p>
                <p className="text-slate-500 text-[11px] font-medium">{log.detail}</p>
              </div>
            </div>
          ))}
          <div className="pt-4 flex gap-6 animate-pulse items-center">
            <span className="text-slate-600 shrink-0 font-bold">[{new Date().toLocaleTimeString('en-US', { hour12: false }).slice(0, 8)}]</span>
            <span className="text-blue-500 font-black tracking-widest">IDLE</span>
            <div className="flex items-center gap-2">
              <span className="text-slate-500 font-medium italic">Awaiting document stream...</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function UploadModal({ onClose, t, lang }) {
  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-6 animate-in fade-in duration-300" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
      <div className="absolute inset-0 bg-[#0F172A]/80 backdrop-blur-sm" onClick={onClose}></div>
      <div className="bg-white rounded-[32px] shadow-2xl w-full max-w-xl relative z-10 overflow-hidden ring-1 ring-white/20 animate-in zoom-in-95 slide-in-from-bottom-8 duration-500">
        <div className="px-10 py-8 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
          <div className={lang === 'ar' ? 'text-right' : 'text-left'}>
            <h3 className="text-2xl font-black text-slate-900 tracking-tight">Import Data</h3>
            <p className="text-sm text-slate-500 font-medium italic">Add new knowledge to the organizational brain.</p>
          </div>
          <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-900 hover:bg-slate-200 rounded-xl transition-all font-bold">Close</button>
        </div>
        <div className="p-10 space-y-8">
          <div className="border-4 border-dashed border-slate-100 rounded-[32px] p-12 flex flex-col items-center gap-4 bg-slate-50/50 hover:border-blue-200 hover:bg-blue-50/30 transition-all cursor-pointer group">
            <div className="w-16 h-16 rounded-2xl bg-white flex items-center justify-center shadow-md group-hover:scale-110 group-hover:rotate-3 transition-all">
              <Upload className="w-8 h-8 text-blue-600" />
            </div>
            <div className="text-center">
              <p className="text-lg font-black text-slate-800 tracking-tight">Drop your archives here</p>
            </div>
          </div>
        </div>
        <div className="px-10 py-8 bg-slate-50 border-t border-slate-100 flex gap-4">
          <button 
            onClick={onClose}
            className="flex-1 px-6 py-4 rounded-2xl text-sm font-bold text-slate-500 hover:bg-white border border-transparent hover:border-slate-200 transition-all"
          >
            Abort
          </button>
          <button className="flex-1 px-6 py-4 bg-[#1F3864] text-white rounded-2xl text-sm font-bold hover:bg-[#162a4b] transition-all shadow-lg shadow-blue-900/20 active:scale-95">
            Initialize Ingestion
          </button>
        </div>
      </div>
    </div>
  );
}
