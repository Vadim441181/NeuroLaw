import FileDropzone from "../../components/FileDropzone"
import {useState, type SubmitEvent} from 'react'
import {FileUp, Download} from 'lucide-react'



export default function DocumentUpload() {

    const [selectedFile, setSelectedFile] = useState<File | null>(null)
    const [documentType, setDocumentType] = useState('')
    const [documentTitle, setDocumentTitle] = useState('')
    const [category, setCategory] = useState('')
    const [comment, setComment] = useState('')
    const [documents, setDocuments] = useState<{ id: string; title: string }[]>([])
    const [dropzoneKey, setDropzoneKey] = useState(0)

    const handleSubmit = (e: SubmitEvent<HTMLFormElement>) => {
        e.preventDefault()
        const title = documentTitle.trim()
        const docCategory = category.trim()
        if (!selectedFile || !title || !documentType || !docCategory) {
            window.alert('Выберите файл и заполните название, тип и категорию документа.');
            return;
        }

        const newDocument = {
            id: crypto.randomUUID(),
            title,
        }

        setDocuments(prevDocuments => [newDocument, ...prevDocuments])
        setDocumentTitle('')
        setDocumentType('')
        setCategory('')
        setComment('')
        setSelectedFile(null)
        setDropzoneKey(key => key + 1)
    }


    const fieldClassName = 'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus-visible:outline-2 focus-visible:outline-indigo-500';
    return (
       <div className="space-y-6">
            <form onSubmit={handleSubmit} className="grid items-stretch gap-4 lg:grid-cols-2">
                <div className="min-w-0 lg:flex">
                    <FileDropzone key={dropzoneKey} file={selectedFile} onFileSelect={setSelectedFile} />
                </div>

                <div className="min-w-0 space-y-4 rounded-2xl border border-indigo-100 bg-white p-5">
                    <div className="flex items-center gap-2">
                        <FileUp size={20} className="text-indigo-600" aria-hidden="true" />
                        <h2 className="text-lg font-semibold">Информация о документе</h2>
                    </div>

                    <label htmlFor="document-title">
                        Название документа
                        <span className="ml-1 text-red-600" aria-hidden="true">*</span>
                    </label>
                    <input 
                        type="text" 
                        id="document-title"
                        value={documentTitle}
                        onChange={(e) => setDocumentTitle(e.currentTarget.value)}
                        required
                        className={fieldClassName}
                    />

                    <label htmlFor="document-type">
                        Тип документа
                        <span className="ml-1 text-red-600" aria-hidden="true">*</span>
                    </label>
                    <select
                        id="document-type"
                        value={documentType}
                        onChange={(e) => setDocumentType(e.currentTarget.value)}
                        required
                        className={fieldClassName}
                    >
                        <option value="" disabled>Выберите тип документа</option>
                        <option value="contract">Договор</option>
                        <option value="agreement">Соглашение</option>
                        <option value="add-agreement">Дополнительное соглашение</option>
                        <option value="proxy">Доверенность</option>
                        <option value="else">Иное</option>
                    </select>

                    <label htmlFor="category">
                        Категория
                        <span className="ml-1 text-red-600" aria-hidden="true">*</span>
                    </label>
                    <input 
                        id="category"
                        type="text"
                        value={category}
                        onChange={(e) => setCategory(e.currentTarget.value)}
                        required
                        className={fieldClassName}
                    />

                    <label htmlFor="comment">Комментарий</label>
                    <textarea 
                        id="comment"
                        value={comment}
                        onChange={(e) => setComment(e.currentTarget.value)}
                        maxLength={500}
                        className={fieldClassName}
                    />
                    <p className="text-right text-xs text-slate-500">
                        {comment.length} / 500
                    </p>

                    <button type="submit"
                        disabled={!selectedFile}
                        className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                        <Download />
                        Загрузить документ 
                    </button>
                </div>
                
            </form>

             {documents.length > 0 && (
                <section className="rounded-2xl border border-indigo-100 bg-white p-5">
                    <h2 className="text-lg font-semibold">Загруженные документы</h2>

                    <ul className="mt-3 divide-y divide-slate-100">
                        {documents.map((document) => (
                            <li key={document.id} className="py-2">
                                {document.title}
                            </li>
                        ))}
                    </ul>
                </section>
            )}
       </div>
        
    )
}