function ExperienceEducation({
  experienceStatus,
  experienceRequirement,
  educationMatch,
  educationRequirement
}) {
  const experienceStatusValue =
    experienceStatus?.status || "not_specified"

  const educationStatus =
    educationMatch?.status || "not_specified"

  const educationFields =
    educationMatch?.field_matches || []

  const educationMessage =
    educationMatch?.message ||
    "Education requirement analysis"

  const labels = {eligible: "Eligible", matched: "Matched", unknown: "Needs Review",
    gap: "Gap Identified", not_specified: "Not Specified"}
  return (
    <div className="experience-education-grid">
      <div className="result-card">
        <h2>Experience</h2>

        <div className={`status-badge ${experienceStatusValue}`}>
          {labels[experienceStatusValue]}
        </div>

        <p>
          {experienceStatus?.message ||
            "Experience requirement analysis"}
        </p>

        <div className="info-row">
          <span>Required</span>

          <strong>
            {experienceRequirement?.required_years == null ? "Not specified" : `${experienceRequirement.required_years} years`}
          </strong>
        </div>

        <div className="info-row">
          <span>Resume evidence</span>

          <strong>
            {experienceStatus?.candidate_years == null ? "Years not identified" : `${experienceStatus.candidate_years} years`}
          </strong>
        </div>
      </div>

      <div className="result-card">
        <h2>Education</h2>

        <div className={`status-badge ${educationStatus}`}>
          {labels[educationStatus]}
        </div>

        <p>{educationMessage}</p>

        <div className="info-row">
          <span>Required Degree</span>

          <strong>
            {educationRequirement?.required_degree ||
              "Not specified"}
          </strong>
        </div>

        <div className="info-row">
          <span>Matching Field</span>

          <strong>
            {educationFields.length > 0
              ? educationFields.join(", ")
              : educationRequirement?.required_fields?.length ? "No matching field found" : "No field specified"}
          </strong>
        </div>
      </div>
    </div>
  )
}

export default ExperienceEducation