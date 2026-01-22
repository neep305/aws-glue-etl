'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'
import { Play, RefreshCw, Terminal, CheckCircle, XCircle, FileCode, ArrowLeft } from 'lucide-react'

interface Job {
  job_name: string
  file_path: string
  description?: string
}

interface JobResult {
  success: boolean
  job_name: string
  exit_code: number
  stdout: string
  stderr: string
  message: string
}

export default function JobsPage() {
  const router = useRouter()
  const [jobs, setJobs] = useState<Job[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedJob, setSelectedJob] = useState<string | null>(null)
  const [executing, setExecuting] = useState(false)
  const [result, setResult] = useState<JobResult | null>(null)
  const [jobArgs, setJobArgs] = useState<Record<string, string>>({})
  const [newArgKey, setNewArgKey] = useState('')
  const [newArgValue, setNewArgValue] = useState('')

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  useEffect(() => {
    fetchJobs()
  }, [])

  const fetchJobs = async () => {
    setLoading(true)
    try {
      const token = localStorage.getItem('jwt_token')
      if (!token) {
        router.push('/login')
        return
      }

      const response = await axios.get(`${API_URL}/api/jobs`, {
        headers: { Authorization: `Bearer ${token}` }
      })

      setJobs(response.data.jobs)
    } catch (error: any) {
      console.error('Failed to fetch jobs:', error)
      if (error.response?.status === 401) {
        router.push('/login')
      }
    } finally {
      setLoading(false)
    }
  }

  const runJob = async (jobName: string) => {
    setExecuting(true)
    setResult(null)

    console.log('🚀 Running job:', { jobName, args: jobArgs })

    try {
      const token = localStorage.getItem('jwt_token')
      
      const response = await axios.post(
        `${API_URL}/api/jobs/run`,
        {
          job_name: jobName,
          job_args: jobArgs
        },
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      )

      setResult(response.data)
      console.log('✅ Job result:', response.data)
    } catch (error: any) {
      console.error('❌ Job execution failed:', error)
      setResult({
        success: false,
        job_name: jobName,
        exit_code: -1,
        stdout: '',
        stderr: error.response?.data?.detail || error.message,
        message: 'Job execution failed'
      })
    } finally {
      setExecuting(false)
    }
  }

  const addArg = () => {
    if (newArgKey && newArgValue) {
      setJobArgs({ ...jobArgs, [newArgKey]: newArgValue })
      setNewArgKey('')
      setNewArgValue('')
    }
  }

  const removeArg = (key: string) => {
    const updated = { ...jobArgs }
    delete updated[key]
    setJobArgs(updated)
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold text-gray-900 mb-2">
              AWS Glue Jobs
            </h1>
            <p className="text-gray-600">
              Execute Glue ETL jobs locally in glue-dev container
            </p>
          </div>
          <button
            onClick={() => router.push('/dashboard')}
            className="flex items-center gap-2 px-4 py-2 bg-white rounded-lg shadow hover:bg-gray-50 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </button>
        </div>

        {/* Jobs List */}
        {loading ? (
          <div className="bg-white rounded-lg shadow-xl p-8 text-center">
            <RefreshCw className="w-12 h-12 text-blue-600 animate-spin mx-auto mb-4" />
            <p className="text-gray-600">Loading jobs...</p>
          </div>
        ) : jobs.length === 0 ? (
          <div className="bg-white rounded-lg shadow-xl p-8 text-center">
            <FileCode className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600">No jobs found in jobs/ directory</p>
          </div>
        ) : (
          <div className="grid gap-6">
            {jobs.map((job) => (
              <div
                key={job.job_name}
                className={`bg-white rounded-lg shadow-xl p-6 transition-all ${
                  selectedJob === job.job_name ? 'ring-2 ring-blue-500' : ''
                }`}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-start gap-4">
                    <FileCode className="w-8 h-8 text-blue-600 mt-1" />
                    <div>
                      <h3 className="text-xl font-semibold text-gray-900">
                        {job.job_name}
                      </h3>
                      <p className="text-sm text-gray-500">{job.file_path}</p>
                      {job.description && (
                        <p className="text-sm text-gray-600 mt-1">{job.description}</p>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      setSelectedJob(job.job_name === selectedJob ? null : job.job_name)
                      setResult(null)
                    }}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      selectedJob === job.job_name
                        ? 'bg-gray-200 text-gray-700'
                        : 'bg-blue-600 text-white hover:bg-blue-700'
                    }`}
                  >
                    {selectedJob === job.job_name ? 'Cancel' : 'Configure'}
                  </button>
                </div>

                {/* Job Configuration Panel */}
                {selectedJob === job.job_name && (
                  <div className="mt-6 pt-6 border-t border-gray-200">
                    <h4 className="font-semibold text-gray-900 mb-4">Job Arguments</h4>
                    
                    {/* Current Arguments */}
                    {Object.keys(jobArgs).length > 0 && (
                      <div className="mb-4 space-y-2">
                        {Object.entries(jobArgs).map(([key, value]) => (
                          <div
                            key={key}
                            className="flex items-center gap-2 bg-gray-50 p-3 rounded-lg"
                          >
                            <span className="font-mono text-sm text-gray-700">
                              --{key} = {value}
                            </span>
                            <button
                              onClick={() => removeArg(key)}
                              className="ml-auto text-red-600 hover:text-red-800"
                            >
                              <XCircle className="w-4 h-4" />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Add New Argument */}
                    <div className="flex gap-2 mb-4">
                      <input
                        type="text"
                        placeholder="Key (e.g., database)"
                        value={newArgKey}
                        onChange={(e) => setNewArgKey(e.target.value)}
                        className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <input
                        type="text"
                        placeholder="Value"
                        value={newArgValue}
                        onChange={(e) => setNewArgValue(e.target.value)}
                        className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <button
                        onClick={addArg}
                        disabled={!newArgKey || !newArgValue}
                        className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
                      >
                        Add
                      </button>
                    </div>

                    {/* Run Button */}
                    <button
                      onClick={() => runJob(job.job_name)}
                      disabled={executing}
                      className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 rounded-lg transition-colors flex items-center justify-center gap-2"
                    >
                      {executing ? (
                        <>
                          <RefreshCw className="w-5 h-5 animate-spin" />
                          Executing Job...
                        </>
                      ) : (
                        <>
                          <Play className="w-5 h-5" />
                          Run Job
                        </>
                      )}
                    </button>

                    {/* Result Display */}
                    {result && result.job_name === job.job_name && (
                      <div className="mt-6">
                        <div
                          className={`p-4 rounded-lg mb-4 flex items-center gap-3 ${
                            result.success
                              ? 'bg-green-50 border border-green-200'
                              : 'bg-red-50 border border-red-200'
                          }`}
                        >
                          {result.success ? (
                            <CheckCircle className="w-6 h-6 text-green-600" />
                          ) : (
                            <XCircle className="w-6 h-6 text-red-600" />
                          )}
                          <div>
                            <p
                              className={`font-semibold ${
                                result.success ? 'text-green-900' : 'text-red-900'
                              }`}
                            >
                              {result.message}
                            </p>
                            <p
                              className={`text-sm ${
                                result.success ? 'text-green-700' : 'text-red-700'
                              }`}
                            >
                              Exit code: {result.exit_code}
                            </p>
                          </div>
                        </div>

                        {/* Output */}
                        {result.stdout && (
                          <div className="mb-4">
                            <h5 className="font-semibold text-gray-900 mb-2">Output</h5>
                            <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto text-xs max-h-96 overflow-y-auto">
                              {result.stdout}
                            </pre>
                          </div>
                        )}

                        {/* Errors */}
                        {result.stderr && (
                          <div>
                            <h5 className="font-semibold text-red-900 mb-2">Errors</h5>
                            <pre className="bg-red-50 text-red-900 p-4 rounded-lg overflow-x-auto text-xs max-h-96 overflow-y-auto border border-red-200">
                              {result.stderr}
                            </pre>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* CLI Hint */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <Terminal className="w-6 h-6 text-blue-600 mt-1" />
            <div>
              <h3 className="font-semibold text-blue-900 mb-2">CLI Alternative</h3>
              <p className="text-blue-800 text-sm mb-3">
                You can also run jobs using the CLI tool:
              </p>
              <pre className="bg-blue-900 text-blue-100 p-3 rounded font-mono text-xs overflow-x-auto">
                python -m cli.run_job list{'\n'}
                python -m cli.run_job run --job sample_etl{'\n'}
                python -m cli.run_job run --job sample_etl --arg database=my_db
              </pre>
            </div>
          </div>
        </div>
      </div>
    </main>
  )
}
