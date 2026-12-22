// The dialog of this app. `actions` are its buttons.
export default function Dialog({ title, children, actions }) {
  return (
    <div className="backdrop">
      <div role="dialog" aria-modal="true" aria-label={title} className="dialog">
        <h2>{title}</h2>
        {children}
        <div className="actions">{actions}</div>
      </div>
    </div>
  );
}
