import { NavLink, Outlet } from 'react-router';

type AppLayoutProps = {
    role: 'lawyer' | 'admin';
};

const navigation = {
    lawyer: {
        title: 'Кабинет юриста',
        items: [
            { to: '/dashboard', label: 'Главная' },
            { to: '/upload', label: 'Загрузка документа' },
            { to: '/check', label: 'Проверка документа' },
            { to: '/history', label: 'История проверок' },
            { to: '/compare', label: 'Сравнение версий' },
        ],
    },
    admin: {
        title: 'Администрирование',
        items: [
            { to: '/admin/users', label: 'Пользователи' },
            { to: '/admin/requirements', label: 'Корпоративные требования' },
            { to: '/admin/integrations', label: 'Интеграции' },
        ],
    },
};

export default function AppLayout({ role }: AppLayoutProps) {
    const { title, items } = navigation[role];

    return (
        <div className="flex min-h-screen flex-col md:flex-row">
            <aside className="bg-slate-900 p-4 text-white md:w-60 md:shrink-0">
                <div className="mb-4 text-xl font-semibold">NeuroLaw</div>
                <div className="mb-4 text-x2">Анализ юридических документов</div>

                <nav aria-label="Основное меню" className="space-y-1">
                    {items.map(({ to, label }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end
                            className={({ isActive }) =>
                                `block rounded-lg px-3 py-2 ${
                                    isActive
                                        ? 'bg-indigo-600 text-white'
                                        : 'text-slate-200 hover:bg-slate-800'
                                }`
                            }
                        >
                            {label}
                        </NavLink>
                    ))}
                </nav>
            </aside>

            <div className="min-w-0 flex-1">
                <header className="border-b border-slate-200 bg-white px-6 py-4">
                    {title}
                </header>

                <main className="p-6">
                    <Outlet />
                </main>
            </div>
        </div>
    );
}