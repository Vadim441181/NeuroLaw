import { useRef, useState, type SubmitEvent } from 'react';
import { CircleCheck, Lock, Pencil, Search, UserPlus, Users } from 'lucide-react';

export default function AdminUsers() {

    type User = {
        id: string;
        email: string;
        status: 'active' | 'pending' | 'blocked';
        fullName: string;
        lastLogin: string | null;
    }


    const StatusLabels = {
        active: 'Активен',
        pending: 'Ожидает активации',
        blocked: 'Заблокирован',
    }

    const handleToggleStatus = (userId: string) => {
        setUsers((previousUsers) =>
            previousUsers.map((user) => {
                if (user.id !== userId || user.status === 'pending') return user;

                return {
                    ...user,
                    status: user.status === 'blocked' ? 'active' : 'blocked',
                }

            })
        )
    }

    const formatShortName = (fullName: string) => {
        const [surname, ...name] = fullName.trim().split(' ')
        const initials = name.map((name) => `${name.charAt(0).toUpperCase()}.`)
        return [surname, ...initials].join(' ')
    }

    const [users, setUsers] = useState<User[]>([
        {
            id: '1',
            email: 'user1@example.com',
            status: 'active',
            fullName: 'Иванов Иван Иванович',
            lastLogin: '2023-01-01 10:00:00'
        },
        {
            id: '2',
            email: 'user2@example.com',
            status: 'pending',
            fullName: 'Петров Петр Петрович',
            lastLogin: null
        },
        {
            id: '3',
            email: 'user3@example.com',
            status: 'blocked',
            fullName: 'Сидоров Сидор Сидорович',
            lastLogin: '2023-01-03 12:00:00'
        }
    ]);

    const [searchQuery, setSearchQuery] = useState('');
    type StatusFilter = 'all' | User['status'];
    const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
    const query = searchQuery.trim().toLowerCase();
    const filteredUsers = users.filter((user) => {
        const matchesSearch = user.fullName.toLowerCase().includes(query) || 
            user.email.toLowerCase().includes(query)
        const matchesStatus = statusFilter === 'all' || user.status === statusFilter
        return matchesSearch && matchesStatus
    })

    const addLawyerDialogRef = useRef<HTMLDialogElement>(null);


    const [lawyerName, setLawyerName] = useState('')
    const [lawyerEmail, setLawyerEmail] = useState('')

    const handleAddLawyer = (e: SubmitEvent<HTMLFormElement>) => {
        e.preventDefault();
        const fullName = lawyerName.trim().replace(/\s+/g, ' ')
        const email = lawyerEmail.trim().toLowerCase()
        if (!fullName) {
            window.alert('Введите ФИО юриста.');
            return;
        }

        if (users.some((user) => user.email.toLowerCase() === email)) {
            window.alert('Пользователь с такой почтой уже есть.');
            return;
        }

        const newLawyer: User = {
            id: crypto.randomUUID(),
            fullName,
            email,
            status: 'pending',
            lastLogin: null,
        }

        setUsers((previousUsers) => [...previousUsers, newLawyer]);
        addLawyerDialogRef.current?.close();

    }


    const stats = [
        {
            label: 'Всего пользователей',
            count: users.length,
            icon: Users,
            color: 'bg-indigo-50 text-indigo-700',
        },
        {
            label: 'Активные',
            count: users.filter((user) => user.status === 'active').length,
            icon: CircleCheck,
            color: 'bg-emerald-50 text-emerald-700',
        },
        {
            label: 'Заблокированные',
            count: users.filter((user) => user.status === 'blocked').length,
            icon: Lock,
            color: 'bg-rose-50 text-rose-700',
        },
    ];

    const statusColors = {
        active: 'bg-emerald-50 text-emerald-700',
        pending: 'bg-amber-50 text-amber-800',
        blocked: 'bg-rose-50 text-rose-700',
    };

    const fieldClass =
        'rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 focus-visible:outline-2 focus-visible:outline-indigo-500';

    const primaryButtonClass =
        'inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700';

    const actionClass =
        'inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium';


    return (
    <div className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-3">
            {stats.map(({ label, count, icon: Icon, color }) => (
                <div key={label} className={`flex items-center gap-3 rounded-xl p-4 ${color}`}>
                    <div className="rounded-lg bg-white/70 p-2.5">
                        <Icon size={22} aria-hidden="true" />
                    </div>
                    <div>
                        <p className="text-sm font-medium">{label}</p>
                        <p className="text-2xl font-bold text-slate-950">{count}</p>
                    </div>
                </div>
            ))}
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative min-w-0 flex-1">
                <Search
                    size={16}
                    className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-slate-400"
                    aria-hidden="true"
                />
                <input
                    type="search"
                    placeholder="Поиск по ФИО или логину..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.currentTarget.value)}
                    className={`${fieldClass} w-full pl-9`}
                />
            </div>

            <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.currentTarget.value as StatusFilter)}
                className={fieldClass}
            >
                <option value="all">Статус: Все</option>
                <option value="active">{StatusLabels.active}</option>
                <option value="pending">{StatusLabels.pending}</option>
                <option value="blocked">{StatusLabels.blocked}</option>
            </select>

            <button
                type="button"
                onClick={() => addLawyerDialogRef.current?.showModal()}
                className={primaryButtonClass}
            >
                <UserPlus size={16} aria-hidden="true" />
                Добавить юриста
            </button>
        </div>

        <div className="overflow-x-auto rounded-xl border border-indigo-100 bg-white">
            <table className="w-full min-w-[720px] text-left text-sm">
                <thead className="bg-indigo-50 text-slate-700">
                    <tr>
                        {['ФИО', 'Логин', 'Статус', 'Последний вход', 'Действия'].map((column) => (
                            <th key={column} scope="col" className="px-4 py-3 font-semibold">
                                {column}
                            </th>
                        ))}
                    </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                    {filteredUsers.map((user) => (
                        <tr key={user.id} className="hover:bg-slate-50">
                            <td className="px-4 py-3 font-medium text-slate-900">
                                {formatShortName(user.fullName)}
                            </td>
                            <td className="px-4 py-3 text-slate-600">{user.email}</td>
                            <td className="px-4 py-3">
                                <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${statusColors[user.status]}`}>
                                    {StatusLabels[user.status]}
                                </span>
                            </td>
                            <td className="px-4 py-3 whitespace-nowrap text-slate-600">
                                {user.lastLogin ?? '—'}
                            </td>
                            <td className="px-4 py-3">
                                {user.status !== 'pending' && (
                                    <div className="flex flex-wrap gap-2">
                                        <button
                                            type="button"
                                            className={`${actionClass} border-indigo-200 text-indigo-700 hover:bg-indigo-50`}
                                        >
                                            <Pencil size={14} aria-hidden="true" />
                                            Редактировать
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => handleToggleStatus(user.id)}
                                            className={`${actionClass} ${
                                                user.status === 'blocked'
                                                    ? 'border-emerald-200 text-emerald-700 hover:bg-emerald-50'
                                                    : 'border-rose-200 text-rose-700 hover:bg-rose-50'
                                            }`}
                                        >
                                            {user.status === 'blocked' ? 'Разблокировать' : 'Заблокировать'}
                                        </button>
                                    </div>
                                )}
                            </td>
                        </tr>
                    ))}
                    {filteredUsers.length === 0 && (
                        <tr>
                            <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                                Пользователи не найдены
                            </td>
                        </tr>
                    )}
                </tbody>
            </table>
        </div>

        <dialog
            ref={addLawyerDialogRef}
            className="m-auto w-11/12 max-w-md rounded-xl border border-slate-200 bg-white p-6 text-slate-900 shadow-xl backdrop:bg-slate-950/40"
        >
            <h2 id="add-lawyer-title" className="mb-4 text-lg font-semibold">
                Добавить юриста
            </h2>

            <form onSubmit={handleAddLawyer} className="space-y-4">
                <div className="space-y-1.5">
                    <label htmlFor="lawyer-name" className="block text-sm font-medium">ФИО</label>
                    <input
                        id="lawyer-name"
                        type="text"
                        value={lawyerName}
                        onChange={(e) => setLawyerName(e.currentTarget.value)}
                        className={`${fieldClass} w-full`}
                        required
                    />
                </div>

                <div className="space-y-1.5">
                    <label htmlFor="lawyer-email" className="block text-sm font-medium">Email</label>
                    <input
                        id="lawyer-email"
                        type="email"
                        value={lawyerEmail}
                        onChange={(e) => setLawyerEmail(e.currentTarget.value)}
                        className={`${fieldClass} w-full`}
                        required
                    />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                    <button
                        type="button"
                        onClick={() => addLawyerDialogRef.current?.close()}
                        className="rounded-lg border border-slate-200 px-4 py-2 text-sm hover:bg-slate-50"
                    >
                        Отмена
                    </button>
                    <button type="submit" className={primaryButtonClass}>Добавить</button>
                </div>
            </form>
        </dialog>
    </div>
);
}