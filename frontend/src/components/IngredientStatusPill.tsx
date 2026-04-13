interface IngredientStatusPillProps {
  status: 'have' | 'substitute' | 'missing';
  label?: string;
  title?: string;
}

export default function IngredientStatusPill({ status, label, title }: IngredientStatusPillProps) {
  const styles = {
    have: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    substitute: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    missing: 'bg-red-500/10 text-red-400 border-red-500/20',
  };

  const dots = {
    have: 'bg-emerald-400',
    substitute: 'bg-amber-400',
    missing: 'bg-red-400',
  };

  if (!label) {
    return <span className={`inline-block w-2 h-2 rounded-full ${dots[status]}`} title={title} />;
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs rounded-md border ${styles[status]}`} title={title}>
      <span className={`w-1.5 h-1.5 rounded-full ${dots[status]}`} />
      {label}
    </span>
  );
}
