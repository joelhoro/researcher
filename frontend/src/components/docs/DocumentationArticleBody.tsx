import type { Components } from "react-markdown";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Props {
  markdown: string;
}

const components: Partial<Components> = {
  h1: ({ children }) => <h2 className="doc-md__h doc-md__h--1">{children}</h2>,
  h2: ({ children }) => <h3 className="doc-md__h doc-md__h--2">{children}</h3>,
  h3: ({ children }) => <h4 className="doc-md__h doc-md__h--3">{children}</h4>,
  h4: ({ children }) => <h5 className="doc-md__h doc-md__h--4">{children}</h5>,
  h5: ({ children }) => <h6 className="doc-md__h doc-md__h--5">{children}</h6>,
  h6: ({ children }) => <h6 className="doc-md__h doc-md__h--6">{children}</h6>,
  p: ({ children }) => <p className="doc-md__p">{children}</p>,
  a: ({ href, children }) => {
    const external = typeof href === "string" && /^https?:\/\//i.test(href);
    return (
      <a
        href={href}
        className="doc-md__a"
        {...(external ? { target: "_blank", rel: "noreferrer noopener" } : {})}
      >
        {children}
      </a>
    );
  },
  ul: ({ children, className }) => (
    <ul className={["doc-md__ul", className].filter(Boolean).join(" ")}>{children}</ul>
  ),
  ol: ({ children }) => <ol className="doc-md__ol">{children}</ol>,
  li: ({ children }) => <li className="doc-md__li">{children}</li>,
  blockquote: ({ children }) => <blockquote className="doc-md__blockquote">{children}</blockquote>,
  hr: () => <hr className="doc-md__hr" />,
  strong: ({ children }) => <strong className="doc-md__strong">{children}</strong>,
  em: ({ children }) => <em className="doc-md__em">{children}</em>,
  del: ({ children }) => <del className="doc-md__del">{children}</del>,
  table: ({ children }) => (
    <div className="doc-md__table-wrap">
      <table className="doc-md__table">{children}</table>
    </div>
  ),
  thead: ({ children }) => <thead className="doc-md__thead">{children}</thead>,
  tbody: ({ children }) => <tbody className="doc-md__tbody">{children}</tbody>,
  tr: ({ children }) => <tr className="doc-md__tr">{children}</tr>,
  th: ({ children }) => <th className="doc-md__th">{children}</th>,
  td: ({ children }) => <td className="doc-md__td">{children}</td>,
  pre: ({ children }) => <pre className="doc-md__pre">{children}</pre>,
  code: ({ className, children, ...rest }) => {
    const inline = "inline" in rest && (rest as { inline?: boolean }).inline === true;
    if (inline) {
      return <code className="doc-md__code doc-md__code--inline">{children}</code>;
    }
    return <code className={className}>{children}</code>;
  },
  img: ({ src, alt }) => (
    <img src={src ?? undefined} alt={alt ?? ""} className="doc-md__img" loading="lazy" decoding="async" />
  ),
  input: ({ type, checked }) => {
    if (type === "checkbox") {
      return (
        <input
          type="checkbox"
          className="doc-md__task-check"
          checked={Boolean(checked)}
          disabled
          readOnly
        />
      );
    }
    return null;
  },
};

export default function DocumentationArticleBody({ markdown }: Props) {
  return (
    <div className="doc-md">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {markdown}
      </ReactMarkdown>
    </div>
  );
}
