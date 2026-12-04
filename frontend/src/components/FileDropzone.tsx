import {useState, useRef, type ChangeEvent, type DragEvent} from 'react'
import {CloudUpload, FileUp} from 'lucide-react'

type FileDropzoneProps ={
    file: File | null;
    onFileSelect: (file: File) => void;
}

export default function FileDropzone ({file, onFileSelect} : FileDropzoneProps) {
    
    const [error, setError] = useState<string | null>(null)
    const inputRef = useRef<HTMLInputElement>(null);

    const handleSelectedFile = (candidate: File) => {
        const fileName = candidate.name.toLowerCase()
        const isAllowedFormat = fileName.endsWith('.pdf') || fileName.endsWith('.docx')
        if (!isAllowedFormat) {
            setError('Выберите файл в формате PDF или DOCX')
            return
        }
        if (candidate.size > 100000000) {
            setError('Размер файла превышает 100 МБ')
            return 
        }
        setError(null)
        onFileSelect(candidate)
    }

    const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
        const pickedFile = e.currentTarget.files?.[0];
        if (pickedFile) handleSelectedFile(pickedFile)
    }

    const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault()
    }

    const handleDrop = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault()
        const droppedFile = e.dataTransfer.files[0]
        if  (droppedFile) handleSelectedFile(droppedFile)
    }

    return (
    <div
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        className="flex min-h-72 flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-indigo-400 bg-indigo-50 p-6 text-center w-full"
    >
        <CloudUpload size={56} className="text-indigo-600" aria-hidden="true" />

        <p className="text-base font-bold leading-tight text-slate-950">
            Перетащите файл сюда
            <br />
            или нажмите «Выбрать файл»
        </p>

        <p className="text-xs leading-relaxed text-slate-600">
            Поддерживаются форматы PDF и DOCX.
            <br />
            Максимальный размер — 100 МБ.
        </p>

        <input
            type="file"
            ref={inputRef}
            accept=".pdf,.docx"
            onChange={handleFileChange}
            hidden
        />

        <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-6 py-2 text-xs font-medium text-white hover:bg-indigo-700"
        >
            <FileUp size={16} aria-hidden="true" />
            Выбрать файл
        </button>

        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        {file && <p className="max-w-full break-all text-sm text-slate-700">{file.name}</p>}
    </div>
);
}