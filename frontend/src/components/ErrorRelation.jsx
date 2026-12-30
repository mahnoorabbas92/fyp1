const TEXT = {
  propagated_error: 'This repeats or simplifies the value from an earlier mistake, so it is a consequence, not a new mistake.',
  independent_error: 'The step before it was fine, so this is a new mistake.',
  follow_on_error: 'An earlier step was already incorrect. This may follow from it or be a new mistake.',
}

export default function ErrorRelation({ relation }) {
  if (relation === 'first_error') return <p className="step-flag">First mistake in this attempt</p>
  if (!TEXT[relation]) return null
  return <p className="muted small">{TEXT[relation]}</p>
}
