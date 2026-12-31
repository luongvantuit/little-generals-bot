export function RollingText({ text }: { text: string }) {
  return (
    <span className="inline-flex overflow-hidden" aria-label={text}>
      {[...text].map((letter, index) => (
        <span
          key={`${text.length - index}${letter}`}
          aria-hidden
          className="inline-block animate-roll whitespace-pre motion-reduce:animate-none"
        >
          {letter}
        </span>
      ))}
    </span>
  )
}
