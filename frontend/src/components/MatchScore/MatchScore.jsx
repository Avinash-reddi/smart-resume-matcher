function MatchScore({ score, breakdown }) {
  return (
    <div className="result-card match-score-card">
      <h2>Match Score</h2>

      <div className="score-circle">
        <span>{score}%</span>
      </div>

      <p>Estimated match with this posting</p>

      <div className="score-breakdown">
        <h3>Job Match Explanation</h3>

        {breakdown.map((item) => (
          <div className="score-item" key={item.name}>
            <div className="score-item-header">
              <strong>{item.name}</strong>
              <span>{item.score == null ? "Not scored" : `${item.score}%`}</span>
            </div>

            <div className="score-bar">
              <div
                className="score-bar-fill"
                style={{ width: `${Math.min(100, Math.max(0, item.score))}%` }}
              />
            </div>

            <small>
              Weight: {item.weight}% | Contribution: {
                item.contribution.toFixed(2)
              } points
            </small>
          </div>
        ))}
      </div>
    </div>
  )
}

export default MatchScore
