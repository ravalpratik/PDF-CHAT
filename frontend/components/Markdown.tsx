import ReactMarkdown from "react-markdown";

interface MarkdownProps {
  content: string;
}

export function Markdown({ content }: MarkdownProps) {
  return (
    <div className="prose prose-sm prose-gray max-w-none dark:prose-invert">
      <ReactMarkdown
        components={{
          a: ({ ...props }) => (
            <a
              {...props}
              target="_blank"
              rel="noopener noreferrer"
              className="text-brand-600 underline dark:text-brand-400"
            />
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}