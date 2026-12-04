import { NavLink, Outlet, useLocation, matchPath} from 'react-router';
import {
    Bell, CircleQuestionMark, Scale,
    House, CloudUpload, FileText, Clock, Layers,
    Users, ClipboardList, Database,
} from 'lucide-react';

type AppLayoutProps = {
    role: 'lawyer' | 'admin';
};

const navigation = {
    lawyer: {
        items: [
            { to: '/dashboard', label: 'Главная', icon: House },
            { to: '/upload', label: 'Загрузка документа', icon: CloudUpload },
            { to: '/check', label: 'Проверка документа', icon: FileText },
            { to: '/history', label: 'История проверок', icon: Clock },
            { to: '/compare', label: 'Сравнение версий', icon: Layers },
        ],
    },
    admin: {
        items: [
            { to: '/admin/users', label: 'Пользователи', icon: Users },
            { to: '/admin/requirements', label: 'Корпоративные требования', icon: ClipboardList },
            { to: '/admin/integrations', label: 'Интеграции', icon: Database },
        ],
    },
};

export default function AppLayout({ role }: AppLayoutProps) {
    const { items } = navigation[role];
    const {pathname} = useLocation();

    const activeItem = items.find(({to}) => matchPath(to, pathname))
    const pageTitle = matchPath('/history/:checkId', pathname) ? 'Результат проверки' : activeItem?.label
    return (
        <div className="flex min-h-screen flex-col md:flex-row">
            <aside className="bg-slate-900 p-4 text-white md:w-60 md:shrink-0">
               <div className="mb-6 flex items-center gap-3">
                    <div className="grid size-10 shrink-0 place-items-center rounded-full bg-indigo-600">
                        <Scale size={22} aria-hidden="true" />
                    </div>

                    <div>
                        <p className="font-semibold">NeuroLaw</p>
                        <p className="text-xs leading-tight text-slate-300">
                            Анализ юридических документов
                        </p>
                    </div>
                </div>

                <nav  className="space-y-1">
                    {items.map(({ to, label, icon: Icon }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end
                            className={({ isActive }) =>
                            `flex items-center gap-3 rounded-lg px-3 py-2 ${
                                isActive
                                    ? 'bg-indigo-600 text-white'
                                    : 'text-slate-200 hover:bg-slate-800'
                            }`
                            }
                        >
                            <Icon size={18} className="shrink-0" aria-hidden="true" />
                            {label}
                        </NavLink>
                    ))}
                </nav>
            </aside>

            <div className="min-w-0 flex-1">
                <header className="border-b border-slate-200 bg-white px-6 py-4">
                    <div className="flex justify-between">
                        {pageTitle &&  ( 
                            <h1 className="mb-4 text-2xl font-semibold">{pageTitle}</h1>
                        )}
                        <div>
                            <button type='button'  className='p-2' disabled>
                                <Bell size={30} aria-hidden='true' />
                            </button>
                            <button type='button' className='p-2' disabled>
                                <CircleQuestionMark size={30} aria-hidden='true' />
                            </button>
                        </div>
                       
                    </div>
                </header>

                <main className="p-6">
                    <Outlet />
                </main>
            </div>
        </div>
    );
}