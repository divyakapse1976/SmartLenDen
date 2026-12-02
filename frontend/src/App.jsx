
import { useEffect, useState } from 'react'

import {
  Wallet,
  Monitor,
  Server,
  Database,
  CheckCircle2,
  XCircle,
  LoaderCircle,
  RefreshCw,
} from 'lucide-react'

import {
  checkBackendHealth,
  checkDatabaseHealth,
} from './services/api'


function StatusCard({ title, subtitle, Icon, status }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-6 text-center">

      <Icon
        size={32}
        className="mx-auto mb-4 text-sky-blue"
      />

      <h2 className="text-lg font-semibold text-white">
        {title}
      </h2>

      <p className="mt-1 text-sm text-slate-400">
        {subtitle}
      </p>

      <div className="mt-5 flex items-center justify-center gap-2">

        {status === 'checking' ? (
          <>
            <LoaderCircle
              size={18}
              className="animate-spin text-sky-blue"
            />
            <span className="text-sky-blue">
              Checking...
            </span>
          </>
        ) : status === 'connected' ? (
          <>
            <CheckCircle2
              size={18}
              className="text-emerald-green"
            />
            <span className="text-emerald-green">
              Connected
            </span>
          </>
        ) : (
          <>
            <XCircle
              size={18}
              className="text-alert-red"
            />
            <span className="text-alert-red">
              Disconnected
            </span>
          </>
        )}

      </div>
    </div>
  )
}


function App() {

  const [systemStatus, setSystemStatus] = useState({
    backend: 'checking',
    database: 'checking',
    isChecking: true,
  })

  const [checkCount, setCheckCount] = useState(0)


  useEffect(() => {

    let cancelled = false

    async function checkSystem() {

      const results = await Promise.allSettled([
        checkBackendHealth(),
        checkDatabaseHealth(),
      ])

      const backendConnected =
        results[0].status === 'fulfilled' &&
        results[0].value.status === 'healthy'

      const databaseConnected =
        results[1].status === 'fulfilled' &&
        results[1].value.status === 'connected'

      if (!cancelled) {
        setSystemStatus({
          backend: backendConnected
            ? 'connected'
            : 'disconnected',

          database: databaseConnected
            ? 'connected'
            : 'disconnected',

          isChecking: false,
        })
      }
    }

    checkSystem()

    return () => {
      cancelled = true
    }

  }, [checkCount])


  const handleRecheck = () => {

    setSystemStatus({
      backend: 'checking',
      database: 'checking',
      isChecking: true,
    })

    setCheckCount(previous => previous + 1)
  }


  const allConnected =
    systemStatus.backend === 'connected' &&
    systemStatus.database === 'connected'


  return (
    <main className="min-h-screen bg-midnight-navy flex items-center justify-center p-6">

      <div className="w-full max-w-4xl text-center">

        <Wallet
          size={64}
          strokeWidth={1.5}
          className="mx-auto mb-6 text-sky-blue"
        />

        <p className="text-xs tracking-[0.3em] text-sky-blue mb-4">
          AI-POWERED PERSONAL FINANCE
        </p>

        <h1 className="font-heading text-5xl md:text-7xl font-bold text-sky-blue">
          SmartLenDen
        </h1>

        <p className="mt-4 text-xl text-cloud-white">
          Your Entire Financial World.
        </p>

        <p className="mt-12 mb-5 text-sm tracking-widest text-slate-400">
          SYSTEM CONNECTIVITY
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">

          <StatusCard
            title="Frontend"
            subtitle="React + Vite"
            Icon={Monitor}
            status="connected"
          />

          <StatusCard
            title="Backend"
            subtitle="Python + FastAPI"
            Icon={Server}
            status={systemStatus.backend}
          />

          <StatusCard
            title="Database"
            subtitle="PostgreSQL"
            Icon={Database}
            status={systemStatus.database}
          />

        </div>

        <div className="mt-8">

          {systemStatus.isChecking ? (
            <p className="text-sky-blue">
              Checking system connectivity...
            </p>
          ) : allConnected ? (
            <p className="flex items-center justify-center gap-2 text-emerald-green">
              <CheckCircle2 size={22} />
              All systems operational
            </p>
          ) : (
            <p className="text-alert-red">
              System connection issue detected
            </p>
          )}

        </div>

        <button
          onClick={handleRecheck}
          disabled={systemStatus.isChecking}
          className="mt-6 inline-flex items-center gap-2 rounded-xl bg-sky-blue px-6 py-3 font-semibold text-midnight-navy hover:opacity-90 transition disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <RefreshCw
            size={18}
            className={
              systemStatus.isChecking
                ? 'animate-spin'
                : ''
            }
          />
          Recheck Connection
        </button>

        <p className="mt-8 text-xs text-slate-400">
          SmartLenDen • Development Version 0.1.0
        </p>

      </div>

    </main>
  )
}

export default App
