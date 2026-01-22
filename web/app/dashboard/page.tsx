'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'
import { Database, HardDrive, Workflow, AlertCircle, CheckCircle, XCircle, LogOut, Play } from 'lucide-react'

interface ServiceAccess {
  accessible: boolean
  count?: number | null
  error?: string | null
}

interface VerificationData {
  identity?: {
    account: string
    user_id: string
    arn: string
  } | null
  glue: ServiceAccess
  s3: ServiceAccess
  redshift: ServiceAccess
  errors: Record<string, string>
  credential_source?: string | null
}

export default function DashboardPage() {
  const router = useRouter()
  const [loading, setLoading] = useState(true)
  const [data, setData] = useState<VerificationData | null>(null)
  const [error, setError] = useState<string | null>(null)

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  useEffect(() => {
    fetchVerification()
  }, [])

  const fetchVerification = async () => {
    setLoading(true)
    setError(null)

    // Try verify-current first (works with CLI-set credentials)
    try {
      const response = await axios.get(`${API_URL}/api/auth/verify-current`)
      setData(response.data)
      setLoading(false)
      return
    } catch (err: any) {
      console.log('verify-current failed, trying JWT verification...', err.response?.status)
    }

    // Fallback to JWT-based verification (KLAM-authenticated)
    const token = localStorage.getItem('jwt_token')

    if (!token) {
      setError('No credentials found. Please login or configure credentials via CLI.')
      setLoading(false)
      return
    }

    try {
      const response = await axios.get(`${API_URL}/api/auth/verify`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      setData(response.data)
    } catch (err: any) {
      console.error('Verification error:', err)
      if (err.response?.status === 401 || err.response?.status === 404) {
        // Token expired or invalid
        localStorage.removeItem('jwt_token')
        setError('Session expired. Please login again.')
      } else {
        setError('Failed to verify AWS services')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('jwt_token')
    router.push('/')
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Verifying AWS services...</p>
        </div>
      </div>
    )
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900">AWS Service Dashboard</h1>
            <p className="text-gray-600 mt-2">View your AWS service access status</p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={() => router.push('/jobs')}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
            >
              <Play className="w-4 h-4" />
              Run Jobs
            </button>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6 flex items-start">
            <AlertCircle className="w-5 h-5 text-red-600 mr-3 flex-shrink-0 mt-0.5" />
            <p className="text-red-800">{error}</p>
          </div>
        )}

        {/* Identity Card */}
        {data?.identity && (
          <div className="bg-white rounded-lg shadow-lg p-6 mb-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-2xl font-semibold flex items-center gap-2">
                <CheckCircle className="w-6 h-6 text-green-600" />
                AWS Identity
              </h2>
              {data.credential_source && (
                <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm font-medium">
                  Source: {data.credential_source.toUpperCase()}
                </span>
              )}
            </div>
            <div className="grid md:grid-cols-3 gap-4">
              <div>
                <p className="text-sm text-gray-600">Account ID</p>
                <p className="text-lg font-mono">{data.identity.account}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">User ARN</p>
                <p className="text-sm font-mono break-all">{data.identity.arn}</p>
              </div>
              <div>
                <p className="text-sm text-gray-600">User ID</p>
                <p className="text-sm font-mono">{data.identity.user_id}</p>
              </div>
            </div>
          </div>
        )}

        {/* Service Cards */}
        <div className="grid md:grid-cols-3 gap-6">
          {/* AWS Glue */}
          <ServiceCard
            icon={<Workflow className="w-8 h-8" />}
            title="AWS Glue"
            accessible={data?.glue.accessible || false}
            count={data?.glue.count}
            countLabel="Jobs"
            error={data?.glue.error}
            color="blue"
          />

          {/* Amazon S3 */}
          <ServiceCard
            icon={<HardDrive className="w-8 h-8" />}
            title="Amazon S3"
            accessible={data?.s3.accessible || false}
            count={data?.s3.count}
            countLabel="Buckets"
            error={data?.s3.error}
            color="green"
          />

          {/* Amazon Redshift */}
          <ServiceCard
            icon={<Database className="w-8 h-8" />}
            title="Amazon Redshift"
            accessible={data?.redshift.accessible || false}
            count={data?.redshift.count}
            countLabel="Clusters"
            error={data?.redshift.error}
            color="purple"
          />
        </div>

        {/* Refresh Button */}
        <div className="text-center mt-8">
          <button
            onClick={fetchVerification}
            className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          >
            Refresh Status
          </button>
        </div>
      </div>
    </main>
  )
}

interface ServiceCardProps {
  icon: React.ReactNode
  title: string
  accessible: boolean
  count?: number | null
  countLabel?: string
  error?: string | null
  color: 'blue' | 'green' | 'purple'
}

function ServiceCard({ icon, title, accessible, count, countLabel, error, color }: ServiceCardProps) {
  const colorClasses = {
    blue: 'text-blue-600 bg-blue-50 border-blue-200',
    green: 'text-green-600 bg-green-50 border-green-200',
    purple: 'text-purple-600 bg-purple-50 border-purple-200',
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex items-start justify-between mb-4">
        <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
          {icon}
        </div>
        {accessible ? (
          <CheckCircle className="w-6 h-6 text-green-600" />
        ) : (
          <XCircle className="w-6 h-6 text-red-600" />
        )}
      </div>

      <h3 className="text-xl font-semibold mb-2">{title}</h3>

      {accessible ? (
        <div>
          <p className="text-green-600 font-medium mb-1">✓ Accessible</p>
          {count !== undefined && count !== null && (
            <p className="text-2xl font-bold text-gray-900">
              {count} <span className="text-sm font-normal text-gray-600">{countLabel}</span>
            </p>
          )}
        </div>
      ) : (
        <div>
          <p className="text-red-600 font-medium mb-1">✗ Not Accessible</p>
          {error && (
            <p className="text-sm text-gray-600">{error}</p>
          )}
        </div>
      )}
    </div>
  )
}
