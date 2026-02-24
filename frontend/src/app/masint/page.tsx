"use client";

export default function MasintPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">MASINT Sensor Profiling</h1>
        <p className="text-sm text-gray-400 mt-1">Signal processing, FFT analysis, signature classification</p>
      </div>

      <div className="grid grid-cols-4 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Signatures</p>
          <p className="text-3xl font-bold mt-1 text-cyan-400">3</p>
          <p className="text-xs text-gray-500 mt-1">Vehicle, Generator, Footsteps</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Classifier Accuracy</p>
          <p className="text-3xl font-bold mt-1 text-green-400">—</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Unknown Signals</p>
          <p className="text-3xl font-bold mt-1 text-red-400">0</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">SDR Status</p>
          <p className="text-3xl font-bold mt-1 text-gray-500">OFF</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 min-h-[300px] flex items-center justify-center">
          <div className="text-center text-gray-500">
            <p className="text-lg">Signal Waveform</p>
            <p className="text-sm mt-1">Preprocessed time-domain signal visualization</p>
          </div>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 min-h-[300px] flex items-center justify-center">
          <div className="text-center text-gray-500">
            <p className="text-lg">Frequency Spectrum</p>
            <p className="text-sm mt-1">FFT analysis showing dominant frequencies</p>
          </div>
        </div>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Feature Extraction</h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-gray-500 text-xs uppercase">
              <th className="text-left pb-2">Feature</th>
              <th className="text-center pb-2">Vehicle</th>
              <th className="text-center pb-2">Generator</th>
              <th className="text-center pb-2">Footsteps</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            {["RMS", "Peak", "Spectral Centroid", "Spectral Bandwidth", "Dominant Freq"].map((f) => (
              <tr key={f}>
                <td className="py-2 text-gray-300">{f}</td>
                <td className="py-2 text-center text-gray-500">—</td>
                <td className="py-2 text-center text-gray-500">—</td>
                <td className="py-2 text-center text-gray-500">—</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
