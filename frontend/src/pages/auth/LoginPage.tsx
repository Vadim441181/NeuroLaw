import {useState, type FormEvent} from 'react'
import { Scale } from 'lucide-react';

export default function Login() {

    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    // const [error, setError] = useState('');
    // const [loading, setLoading] = useState(false);
    // const [success, setSuccess] = useState(false);
    const [showPassword, setShowPassword] = useState(false);

    const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
        e.preventDefault();
         // TODO: Отправить email и пароль в API авторизации.
        // При успехе открыть раздел по роли пользователя,
        // при ошибке показать сообщение под полями.
    };

    const inputClass = 'w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100';
    return (
        <div className="grid min-h-dvh place-items-center bg-linear-to-br from-indigo-100 via-slate-50 to-white px-4 py-10">
            <div className="w-full max-w-sm rounded-2xl border border-indigo-100 bg-white p-6 shadow-lg shadow-indigo-950/5 sm:p-8">
                <div className="mb-6 flex items-center justify-center gap-3">
                    <div className="grid size-10 place-items-center rounded-full bg-indigo-600 text-white">
                        <Scale size={22} />
                    </div>
                    <div className="text-xl font-semibold text-slate-900">NeuroLaw</div>
                </div>

                <h1 className="mb-6 border-t border-slate-100 pt-5 text-2xl font-bold text-slate-950">
                    Вход в систему
                </h1>

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div className="space-y-1.5">
                        <label htmlFor="email" className="block text-sm font-medium text-slate-800">
                            Электронная почта
                        </label>
                        <input
                            id="email"
                            type="email"
                            placeholder="example@email.com"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            className={inputClass}
                            required
                        />
                    </div>

                    <div className="space-y-1.5">
                        <label htmlFor="password" className="block text-sm font-medium text-slate-800">
                            Пароль
                        </label>

                        <div className="relative">
                            <input
                                id="password"
                                type={showPassword ? 'text' : 'password'}
                                placeholder="Введите ваш пароль"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                className={`${inputClass} pr-24 [&::-ms-reveal]:hidden`}
                                required
                            />

                            <button
                                type="button"
                                onClick={() => setShowPassword((visible) => !visible)}
                                className="absolute inset-y-0 right-0 px-3 text-xs font-medium text-indigo-700 hover:text-indigo-950"
                            >
                                {showPassword ? 'Скрыть' : 'Показать'}
                            </button>
                        </div>
                    </div>

                    <button
                        type="submit"
                        className="mt-2 w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-700"
                    >
                        Войти
                    </button>
                </form>
            </div>
        </div>
    );
}