import ResumeImprovement from "../components/ResumeImprovement/ResumeImprovement"
import { useEffect, useRef, useState } from "react"
import ResumeUpload from "../components/ResumeUpload/ResumeUpload"
import JobDescription from "../components/JobDescription/JobDescription"
import MatchScore from "../components/MatchScore/MatchScore"
import SkillAnalysis from "../components/SkillAnalysis/SkillAnalysis"
import ProjectAnalysis from "../components/ProjectAnalysis/ProjectAnalysis"
import ExperienceEducation from "../components/ExperienceEducation/ExperienceEducation"
import AIRecommendations from "../components/AIRecommendations/AIRecommendations"
import "./Dashboard.css"
import { analyzeResume, fetchRecommendations } from "../services/api"


function Dashboard() {
  const [resumeFile, setResumeFile] = useState(null)
  const [jobDescription, setJobDescription] = useState("")
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const request = useRef(null)
  const [advice, setAdvice] = useState(null)
  useEffect(() => () => request.current?.abort(), [])
  const [error, setError] = useState("")
  const [analysisResult, setAnalysisResult] = useState(null)

  const clearResult = () => {
    request.current?.abort()
    setAnalysisResult(null)
    setAdvice(null)
    setIsAnalyzing(false)
    setError("")
  }

  const handleAnalyze = async () => {
    clearResult()

    if (!resumeFile) {
      setError("Please upload your resume.")
      return
    }

    if (!jobDescription.trim()) {
      setError("Please enter a job description.")
      return
    }

    const controller = new AbortController()
    request.current = controller
    const { signal } = controller
    setIsAnalyzing(true)
    try {
      const result = await analyzeResume(resumeFile, jobDescription, signal)
      if (signal.aborted) return
      setAnalysisResult(result)
      setIsAnalyzing(false)
      setAdvice({recommendations: result.ai_recommendations, source: "loading"})
      try {
        const recommendation = await fetchRecommendations(result.recommendation_context, signal)
        if (!signal.aborted) setAdvice(recommendation)
      } catch {
        if (!signal.aborted) setAdvice({recommendations: result.ai_recommendations, source: "rules"})
      }
    } catch (error) {
      if (!signal.aborted) {
        setError(error.message)
        setIsAnalyzing(false)
      }
    }
  }

  return (
    <div className="dashboard">
      <header className="header">
        <h1>Smart Resume Job Matcher</h1>
        <p>AI-powered resume and job description matching</p>
      </header>

      <main className="main-content">
        <section className="input-section">
          <ResumeUpload onFileSelect={file => { clearResult(); setResumeFile(file) }} />

          <JobDescription
            onJobDescriptionChange={value => { clearResult(); setJobDescription(value) }}
          />
        </section>

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        <button
          className="analyze-button"
          onClick={handleAnalyze}
          disabled={isAnalyzing}
        >
          {isAnalyzing ? "Analyzing Resume..." : "Analyze Resume"}
        </button>

        {isAnalyzing && (
          <div className="loading-message">
            <div className="loading-spinner"></div>
            <p>
              Analyzing your resume and job description...
            </p>
          </div>
        )}

        {analysisResult && !isAnalyzing && (
          <>
            <section className="results-section">
              <MatchScore
                score={analysisResult?.final_match_score ?? 0}
                breakdown={analysisResult.score_breakdown}
              />

              <SkillAnalysis
                matchedSkills={analysisResult?.matched_skills || []}
                missingSkills={analysisResult?.missing_skills || []}
              />

              <ProjectAnalysis
                projectMatch={analysisResult?.project_match}
              />

              <ExperienceEducation
                experienceStatus={analysisResult?.experience_status}
                experienceRequirement={analysisResult?.experience_requirement}
                educationMatch={analysisResult?.education_match}
                educationRequirement={analysisResult?.education_requirement}
              />
              <ResumeImprovement
                analysis={analysisResult?.resume_improvement_analysis}
              />
            </section>

            <AIRecommendations
              recommendations={advice?.recommendations || analysisResult.ai_recommendations}
              source={advice?.source || "loading"}
            />
          </>
        )}
      </main>
    </div>
  )
}

export default Dashboard