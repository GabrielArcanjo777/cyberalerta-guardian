import Link from 'next/link'

export default function Marca() {
  return (
    <Link href="/painel" className="marca">
      <svg viewBox="0 0 36 40" width="27" height="30" aria-hidden="true">
        <path d="M18 2.8 31 7.7v10.1c0 8.5-5.2 15-13 19.3C10.2 32.8 5 26.3 5 17.8V7.7L18 2.8Z" />
        <path d="m11.5 19.3 4.2 4.2 8.9-9.2" />
      </svg>
      Guardian
    </Link>
  )
}
