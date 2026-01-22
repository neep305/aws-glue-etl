'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useForm } from 'react-hook-form'
import axios from 'axios'
import { Terminal, AlertCircle, CheckCircle, Sparkles, Key } from 'lucide-react'

type AuthMode = 'cli' | 'credentials'

interface CliFormData {
  curlCommand: string
}

interface CredentialsFormData {
  credentialsText: string
}

export default function LoginPage() {
  const router = useRouter()
  const [authMode, setAuthMode] = useState<AuthMode>('cli')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const [detectedCurl, setDetectedCurl] = useState(false)
  const [detectedCreds, setDetectedCreds] = useState(false)

  const cliForm = useForm<CliFormData>()
  const credsForm = useForm<CredentialsFormData>()

  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  // Watch CLI input
  const cliInput = cliForm.watch('curlCommand', '')
  
  // Watch Credentials input
  const credsInput = credsForm.watch('credentialsText', '')

  // Detect curl command
  const isCurlCommand = (input: string): boolean => {
    const trimmed = input.trim().toLowerCase()
    return (trimmed.startsWith('curl') || trimmed.includes('curl ')) && 
           trimmed.includes('klam.corp.adobe.com')
  }

  // Parse AWS credentials from text
  const parseCredentials = (input: string): { 
    aws_access_key_id?: string
    aws_secret_access_key?: string
    aws_session_token?: string
  } => {
    const lines = input.split('\n')
    const creds: any = {}
    
    lines.forEach(line => {
      const trimmed = line.trim()
      // Find first = and split there (handles values with = in them)
      const eqIndex = trimmed.indexOf('=')
      if (eqIndex === -1) return
      
      const key = trimmed.substring(0, eqIndex).toLowerCase().trim()
      const value = trimmed.substring(eqIndex + 1).trim()
      
      if (key === 'aws_access_key_id') {
        creds.aws_access_key_id = value
      } else if (key === 'aws_secret_access_key') {
        creds.aws_secret_access_key = value
      } else if (key === 'aws_session_token') {
        creds.aws_session_token = value
      }
    })
    
    return creds
  }

  // Auto-detect curl
  useEffect(() => {
    if (authMode === 'cli') {
      setDetectedCurl(isCurlCommand(cliInput))
    }
  }, [cliInput, authMode])

  // Auto-detect credentials
  useEffect(() => {
    if (authMode === 'credentials') {
      const parsed = parseCredentials(credsInput)
      const isValid = parsed.aws_access_key_id && parsed.aws_secret_access_key
      setDetectedCreds(!!isValid)
      console.log('🔑 Credentials validation:', { parsed, isValid, credsInput })
    }
  }, [credsInput, authMode])
  
  // Debug: Log mode changes
  useEffect(() => {
    console.log('🔄 Auth mode changed:', authMode)
  }, [authMode])

  const onCliSubmit = async (data: CliFormData) => {
    if (!isCurlCommand(data.curlCommand)) {
      setError('Please paste a valid KLAM curl command')
      return
    }

    await authenticate({ curl_command: data.curlCommand })
  }

  const onCredsSubmit = async (data: CredentialsFormData) => {
    const parsed = parseCredentials(data.credentialsText)
    
    console.log('🔍 Parsed credentials:', {
      has_access_key: !!parsed.aws_access_key_id,
      has_secret_key: !!parsed.aws_secret_access_key,
      has_session_token: !!parsed.aws_session_token,
      access_key_length: parsed.aws_access_key_id?.length,
      secret_key_length: parsed.aws_secret_access_key?.length,
      session_token_length: parsed.aws_session_token?.length,
    })
    
    if (!parsed.aws_access_key_id || !parsed.aws_secret_access_key) {
      setError('Please provide valid AWS credentials (aws_access_key_id and aws_secret_access_key required)')
      return
    }

    // Build credentials object, only include session_token if it exists
    const credentialsPayload: any = {
      aws_access_key_id: parsed.aws_access_key_id,
      aws_secret_access_key: parsed.aws_secret_access_key,
    }
    
    if (parsed.aws_session_token && parsed.aws_session_token.trim()) {
      credentialsPayload.aws_session_token = parsed.aws_session_token
    }
    
    console.log('📤 Sending credentials payload:', {
      ...credentialsPayload,
      aws_secret_access_key: '***'
    })

    await authenticate({ credentials: credentialsPayload })
  }

  const authenticate = async (payload: any) => {
    setLoading(true)
    setError(null)
    setSuccess(false)

    console.log('🚀 Authentication request:', { 
      mode: payload.curl_command ? 'CLI' : 'Credentials',
      payload: payload.credentials ? { ...payload.credentials, aws_secret_access_key: '***' } : payload
    })

    try {
      // Step 1: Login and get JWT token
      const loginResponse = await axios.post(`${API_URL}/api/auth/login`, payload)
      console.log('✅ Login successful:', loginResponse.data)
      const { access_token } = loginResponse.data

      // Store token in localStorage
      localStorage.setItem('jwt_token', access_token)

      // Step 2: Save credentials to file
      await axios.post(
        `${API_URL}/api/auth/save-credentials`,
        { profile: 'default' },
        {
          headers: {
            Authorization: `Bearer ${access_token}`,
          },
        }
      )

      setSuccess(true)

      // Redirect to dashboard after 1 second
      setTimeout(() => {
        router.push('/dashboard')
      }, 1000)

    } catch (err: any) {
      console.error('❌ Authentication error:', err)
      console.error('❌ Error response:', err.response?.data)
      
      if (err.response?.data?.detail) {
        setError(err.response.data.detail)
      } else if (err.message) {
        setError(`Authentication failed: ${err.message}`)
      } else {
        setError('Authentication failed. Please check your input.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center px-4">
      <div className="max-w-md w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            KLAM Authentication
          </h1>
          <p className="text-gray-600">
            Choose your login method
          </p>
        </div>

        {/* Login Form */}
        <div className="bg-white rounded-lg shadow-xl p-8">
          {/* Mode Toggle */}
          <div className="flex mb-6 bg-gray-100 rounded-lg p-1">
            <button
              type="button"
              onClick={(e) => {
                e.preventDefault()
                console.log('🖱️ CLI Mode button clicked')
                setAuthMode('cli')
              }}
              className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors cursor-pointer ${
                authMode === 'cli'
                  ? 'bg-white text-blue-600 shadow'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Terminal className="inline w-4 h-4 mr-2" />
              Get CLI Mode
            </button>
            <button
              type="button"
              onClick={(e) => {
                e.preventDefault()
                console.log('🖱️ Copy Credentials button clicked')
                setAuthMode('credentials')
              }}
              className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors cursor-pointer ${
                authMode === 'credentials'
                  ? 'bg-white text-blue-600 shadow'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Key className="inline w-4 h-4 mr-2" />
              Copy Credentials
            </button>
          </div>

          {/* CLI Mode Form */}
          {authMode === 'cli' && (
            <form onSubmit={cliForm.handleSubmit(onCliSubmit)} className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  <Terminal className="inline w-4 h-4 mr-2" />
                  KLAM Curl Command
                </label>
                <textarea
                  {...cliForm.register('curlCommand', { required: 'Curl command is required' })}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm resize-none"
                  placeholder="curl -s 'https://klam.corp.adobe.com/pastebin/?id=YOUR_ID&k=YOUR_KEY&f=json'"
                  rows={6}
                />
                {cliForm.formState.errors.curlCommand && (
                  <p className="text-red-600 text-sm mt-1">
                    {cliForm.formState.errors.curlCommand.message}
                  </p>
                )}
                
                {cliInput && (
                  <div className="mt-2 flex items-center text-sm">
                    {detectedCurl ? (
                      <>
                        <Sparkles className="w-4 h-4 text-green-600 mr-2" />
                        <span className="text-green-600 font-medium">
                          ✓ Valid KLAM curl command detected
                        </span>
                      </>
                    ) : (
                      <>
                        <AlertCircle className="w-4 h-4 text-amber-600 mr-2" />
                        <span className="text-amber-600">
                          Waiting for curl command...
                        </span>
                      </>
                    )}
                  </div>
                )}

                <p className="text-gray-500 text-xs mt-2">
                  💡 Paste the entire curl command from KLAM
                </p>
              </div>

              <button
                type="submit"
                disabled={loading || success || !cliInput.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition-colors"
                onClick={() => console.log('🔘 CLI Login button clicked', { disabled: loading || success || !cliInput.trim(), cliInput: cliInput.substring(0, 50) })}
              >
                {loading ? 'Authenticating...' : success ? 'Success!' : 'Login with KLAM'}
              </button>
            </form>
          )}

          {/* Copy Credentials Mode Form */}
          {authMode === 'credentials' && (
            <form onSubmit={credsForm.handleSubmit(onCredsSubmit)} className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  <Key className="inline w-4 h-4 mr-2" />
                  AWS Credentials
                </label>
                <textarea
                  {...credsForm.register('credentialsText', { required: 'Credentials are required' })}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm resize-none"
                  placeholder="aws_access_key_id=ASIA...\naws_secret_access_key=...\naws_session_token=..."
                  rows={8}
                />
                {credsForm.formState.errors.credentialsText && (
                  <p className="text-red-600 text-sm mt-1">
                    {credsForm.formState.errors.credentialsText.message}
                  </p>
                )}
                
                {credsInput && (
                  <div className="mt-2 flex items-center text-sm">
                    {detectedCreds ? (
                      <>
                        <Sparkles className="w-4 h-4 text-green-600 mr-2" />
                        <span className="text-green-600 font-medium">
                          ✓ Valid AWS credentials detected
                        </span>
                      </>
                    ) : (
                      <>
                        <AlertCircle className="w-4 h-4 text-amber-600 mr-2" />
                        <span className="text-amber-600">
                          Waiting for credentials...
                        </span>
                      </>
                    )}
                  </div>
                )}

                <p className="text-gray-500 text-xs mt-2">
                  💡 Paste AWS credentials (aws_access_key_id, aws_secret_access_key, aws_session_token)
                </p>
              </div>

              <button
                type="submit"
                disabled={loading || success || !credsInput.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition-colors"
                onClick={() => console.log('🔘 Credentials Login button clicked', { disabled: loading || success || !credsInput.trim(), credsInput: credsInput.substring(0, 50) })}
              >
                {loading ? 'Authenticating...' : success ? 'Success!' : 'Login with Credentials'}
              </button>
            </form>
          )}

          {/* Error Message */}
          {error && (
            <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4 flex items-start">
              <AlertCircle className="w-5 h-5 text-red-600 mr-3 flex-shrink-0 mt-0.5" />
              <p className="text-red-800 text-sm">{error}</p>
            </div>
          )}

          {/* Success Message */}
          {success && (
            <div className="mt-4 bg-green-50 border border-green-200 rounded-lg p-4 flex items-start">
              <CheckCircle className="w-5 h-5 text-green-600 mr-3 flex-shrink-0 mt-0.5" />
              <p className="text-green-800 text-sm">
                Authentication successful! Redirecting to dashboard...
              </p>
            </div>
          )}

          {/* Example */}
          {authMode === 'cli' && (
            <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="text-sm font-medium text-blue-900 mb-2">Example:</p>
              <code className="text-xs text-blue-800 break-all block">
                curl -s 'https://klam.corp.adobe.com/pastebin/?id=K0AJ...&k=abc...&f=json'
              </code>
            </div>
          )}

          {authMode === 'credentials' && (
            <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
              <p className="text-sm font-medium text-green-900 mb-2">Example:</p>
              <code className="text-xs text-green-800 break-all block whitespace-pre-wrap">
                aws_access_key_id=ASIA3TD2SNRNVEUOOZGH
                aws_secret_access_key=TELNaQ6x1g...
                aws_session_token=IQoJb3JpZ2luX...
              </code>
            </div>
          )}
        </div>

        {/* Help Text */}
        <div className="mt-6 text-center text-sm text-gray-600">
          <p>Need help? Contact your administrator for KLAM credentials.</p>
        </div>

        {/* Back Link */}
        <div className="text-center mt-6">
          <a href="/" className="text-blue-600 hover:text-blue-800 text-sm">
            ← Back to Home
          </a>
        </div>
      </div>
    </main>
  )
}
