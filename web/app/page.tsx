import Link from 'next/link'
import { Database, Shield, Cloud } from 'lucide-react'

export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-16">
        {/* Header */}
        <div className="text-center mb-16">
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            AWS Glue ETL Platform
          </h1>
          <p className="text-xl text-gray-600 mb-8">
            Adobe KLAM Authentication System
          </p>
        </div>

        {/* Features */}
        <div className="grid md:grid-cols-3 gap-8 mb-12">
          <div className="bg-white rounded-lg shadow-lg p-6">
            <Shield className="w-12 h-12 text-blue-600 mb-4" />
            <h3 className="text-xl font-semibold mb-2">Secure Authentication</h3>
            <p className="text-gray-600">
              Adobe KLAM integration for secure AWS credentials
            </p>
          </div>
          
          <div className="bg-white rounded-lg shadow-lg p-6">
            <Database className="w-12 h-12 text-green-600 mb-4" />
            <h3 className="text-xl font-semibold mb-2">Service Verification</h3>
            <p className="text-gray-600">
              Automatic verification of Glue, S3, and Redshift access
            </p>
          </div>
          
          <div className="bg-white rounded-lg shadow-lg p-6">
            <Cloud className="w-12 h-12 text-purple-600 mb-4" />
            <h3 className="text-xl font-semibold mb-2">Multi-Mode Access</h3>
            <p className="text-gray-600">
              CLI and Web UI for flexible authentication
            </p>
          </div>
        </div>

        {/* CTA */}
        <div className="text-center">
          <Link
            href="/login"
            className="inline-block bg-blue-600 hover:bg-blue-700 text-white font-semibold px-8 py-4 rounded-lg shadow-lg transition-colors text-lg"
          >
            Login with KLAM
          </Link>
        </div>

        {/* Documentation Link */}
        <div className="text-center mt-8">
          <Link
            href="/dashboard"
            className="text-blue-600 hover:text-blue-800 underline"
          >
            Go to Dashboard →
          </Link>
        </div>
      </div>
    </main>
  )
}
