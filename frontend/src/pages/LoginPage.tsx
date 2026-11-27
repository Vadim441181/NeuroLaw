import {useState, type FormEvent} from 'react'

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

    return (
        <div className="login-container">
            <h1>Вход в систему</h1>
            <form onSubmit={handleSubmit}>
                <div className="form-group">
                    <label htmlFor="email">Электронная почта</label>
                    <input
                        type="email"
                        id="email"
                        placeholder="example@email.com"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        required
                    />
                </div>
                <div className="form-group">

                    <label htmlFor="password">Пароль</label>
                    <div className="password-field">
                        <input
                            type={showPassword ? "text" : "password"}
                            id="password"
                            placeholder="Введите ваш пароль"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                        />

                        <button
                            className="hide-show-button"
                            type='button'
                            onClick={()=>setShowPassword((visible) => !visible)}
                        >
                            {showPassword ? "Скрыть" : "Показать"}
                        </button>
                    </div>
                </div>
                <button 
                    className ="w-full rounded-lg bg-blue-600 px-4 py-2.5 font-medium text-white hover:bg-blue-700" 
                    type="submit"
                >
                    Войти
                </button>
            </form>
        </div>

    )
}