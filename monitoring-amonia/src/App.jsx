import React, { useState, useEffect } from 'react';
import { Activity, Droplets, Thermometer, Wind, AlertTriangle, CheckCircle, XCircle, TrendingUp, Zap, Brain } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const AmmoniaDashboard = () => {
  const [currentData, setCurrentData] = useState(null);
  const [mlStatus, setMlStatus] = useState(null);
  const [historicalData, setHistoricalData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [mlConnected, setMlConnected] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [countdown, setCountdown] = useState(30);

  // Configuration
  const THINGSPEAK_CHANNEL_ID = '3202648';
  const THINGSPEAK_READ_API_KEY = 'QB636JVQFH3YWE5P';
  const ML_API_URL = 'http://localhost:5000/api';  // Ganti dengan URL backend ML kamu

  // Check ML API connection
  const checkMLConnection = async () => {
    try {
      const response = await fetch(`${ML_API_URL}/health`);
      const data = await response.json();
      const connected = data.status === 'ok';
      setMlConnected(connected);
      
      if (connected) {
        console.log('✅ ML API Connected:', data.model_info);
      }
      
      return connected;
    } catch (error) {
      console.error('❌ ML API not connected:', error.message);
      setMlConnected(false);
      return false;
    }
  };

  // Fetch ML prediction
  const fetchMLPrediction = async (amonia, suhu) => {
    try {
      console.log(`🤖 Fetching ML prediction for Amonia=${amonia}, Suhu=${suhu}`);
      
      const response = await fetch(`${ML_API_URL}/predict`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          amonia: amonia,
          suhu: suhu
        })
      });

      const result = await response.json();
      
      if (result.success) {
        console.log(`✅ ML Prediction: ${result.status} (${result.confidence}%)`);
        
        // Set ML status langsung dari response
        setMlStatus({
          status: result.status,  // AMAN / WASPADA / BAHAYA
          confidence: result.confidence,
          recommendation: result.recommendation,
          recommendationTitle: result.recommendation_title,
          actions: result.actions,
          probabilities: result.probabilities
        });
        return result;
      } else {
        console.error('❌ ML prediction failed:', result.error);
      }
    } catch (error) {
      console.error('❌ Error fetching ML prediction:', error.message);
      setMlStatus(null);
    }
    return null;
  };

  // Fetch ThingSpeak data
  const fetchData = async () => {
    setIsRefreshing(true);
    console.log('📡 Fetching data from ThingSpeak...');
    
    try {
      const response = await fetch(
        `https://api.thingspeak.com/channels/${THINGSPEAK_CHANNEL_ID}/feeds.json?api_key=${THINGSPEAK_READ_API_KEY}&results=50`
      );
      const data = await response.json();

      if (data.feeds && data.feeds.length > 0) {
        const latest = data.feeds[data.feeds.length - 1];
        const amonia = parseFloat(latest.field1) || 0;
        const suhu = parseFloat(latest.field2) || 0;
        const kelembaban = parseFloat(latest.field3) || 0;

        console.log(`📊 Sensor Data: Amonia=${amonia}, Suhu=${suhu}°C, Kelembaban=${kelembaban}%`);

        setCurrentData({
          amonia: amonia,
          suhu: suhu,
          kelembaban: kelembaban,
          timestamp: latest.created_at
        });

        // Fetch ML prediction dengan data terbaru
        if (mlConnected) {
          await fetchMLPrediction(amonia, suhu);
        } else {
          console.warn('⚠️ ML API not connected, skipping prediction');
        }

        // Historical data untuk chart
        const chartData = data.feeds.slice(-25).map(feed => ({
          time: new Date(feed.created_at).toLocaleTimeString('id-ID', {
            hour: '2-digit',
            minute: '2-digit'
          }),
          amonia: parseFloat(feed.field1) || 0,
          suhu: parseFloat(feed.field2) || 0,
          kelembaban: parseFloat(feed.field3) || 0
        }));
        setHistoricalData(chartData);
        setLastUpdate(new Date());
        
        console.log('✅ Data refresh completed');
      }
      setLoading(false);
      setIsRefreshing(false);
    } catch (error) {
      console.error('❌ Error fetching data:', error);
      setLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    // Initial fetch
    checkMLConnection().then(() => {
      fetchData();
    });
    
    // Auto refresh setiap 30 detik
    const refreshInterval = setInterval(() => {
      console.log('🔄 Auto-refresh: Fetching new data...');
      checkMLConnection().then(() => {
        fetchData();
      });
      setCountdown(30); // Reset countdown
    }, 30000); // 30 detik
    
    // Countdown timer
    const countdownInterval = setInterval(() => {
      setCountdown(prev => {
        if (prev <= 1) return 30;
        return prev - 1;
      });
    }, 1000);
    
    return () => {
      clearInterval(refreshInterval);
      clearInterval(countdownInterval);
    };
  }, []);

  // Get status styling berdasarkan ML prediction
  const getStatusStyle = (status) => {
    const styles = {
      'AMAN': {
        text: 'AMAN',
        color: 'bg-green-500',
        textColor: 'text-green-700',
        bgLight: 'bg-green-50',
        icon: CheckCircle
      },
      'WASPADA': {
        text: 'WASPADA',
        color: 'bg-yellow-500',
        textColor: 'text-yellow-700',
        bgLight: 'bg-yellow-50',
        icon: AlertTriangle
      },
      'BAHAYA': {
        text: 'BAHAYA',
        color: 'bg-red-500',
        textColor: 'text-red-700',
        bgLight: 'bg-red-50',
        icon: XCircle
      }
    };
    
    return styles[status] || styles['AMAN'];
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600 text-lg">Memuat data sensor...</p>
        </div>
      </div>
    );
  }

  const statusStyle = mlStatus ? getStatusStyle(mlStatus.status) : getStatusStyle('AMAN');
  const StatusIcon = statusStyle.icon;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-cyan-50 p-4 md:p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="bg-white rounded-2xl shadow-xl p-6 mb-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div>
              <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-3">
                <Activity className="text-blue-600" size={36} />
                Monitoring Kualitas Air Kolam
                {mlConnected && (
                  <span className="text-sm font-normal px-3 py-1 bg-purple-100 text-purple-700 rounded-full flex items-center gap-2">
                    <Brain size={16} />
                    ML Powered
                  </span>
                )}
              </h1>
              <p className="text-gray-500 mt-2">Real-time monitoring dengan Machine Learning prediction</p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-500">Update Terakhir</p>
              <p className="text-lg font-semibold text-gray-700">
                {lastUpdate ? lastUpdate.toLocaleTimeString('id-ID') : '-'}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                {isRefreshing ? (
                  <span className="flex items-center gap-1 justify-end text-blue-600">
                    <span className="animate-spin">⟳</span> Refreshing...
                  </span>
                ) : (
                  <span>Next refresh in {countdown}s</span>
                )}
              </p>
              <button
                onClick={() => {
                  checkMLConnection().then(() => fetchData());
                  setCountdown(30);
                }}
                disabled={isRefreshing}
                className={`mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm flex items-center gap-2 ${isRefreshing ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                <Zap size={16} />
                {isRefreshing ? 'Refreshing...' : 'Refresh Now'}
              </button>
            </div>
          </div>
        </div>

        {/* Connection Status Alert */}
        {!mlConnected && (
          <div className="bg-yellow-50 border-l-4 border-yellow-500 rounded-lg p-4 mb-6">
            <div className="flex items-center gap-3">
              <AlertTriangle className="text-yellow-600" size={24} />
              <div>
                <p className="font-semibold text-yellow-800">ML Backend Tidak Terhubung</p>
                <p className="text-sm text-yellow-700">
                  Jalankan backend ML dengan: python app.py
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Status Utama - Traffic Light (UPDATED: Ambil dari ML API) */}
        {mlStatus && mlConnected && (
          <div className={`${statusStyle.bgLight} rounded-2xl shadow-xl p-8 mb-6 border-l-8 ${statusStyle.color}`}>
            <div className="flex items-center gap-4 mb-4">
              <div className={`p-4 rounded-full ${statusStyle.color}`}>
                <StatusIcon className="text-white" size={40} />
              </div>
              <div>
                <p className="text-gray-600 text-sm font-medium flex items-center gap-2">
                  <Brain size={16} />
                  STATUS KOLAM (ML PREDICTION)
                </p>
                <h2 className={`text-4xl font-bold ${statusStyle.textColor}`}>
                  {mlStatus.status}
                </h2>
                <p className="text-sm text-gray-600 mt-1">
                  Confidence: {mlStatus.confidence}%
                </p>
              </div>
            </div>
            
            {/* Rekomendasi Tindakan */}
            <div className="bg-white bg-opacity-60 rounded-xl p-4 mt-4">
              <p className="text-sm text-gray-600 font-medium mb-2">
                📋 {mlStatus.recommendationTitle}
              </p>
              <p className={`text-lg font-semibold ${statusStyle.textColor} mb-3`}>
                {mlStatus.recommendation}
              </p>
              
              {/* List Actions */}
              {mlStatus.actions && mlStatus.actions.length > 0 && (
                <div className="mt-3 space-y-2">
                  {mlStatus.actions.map((action, idx) => (
                    <div key={idx} className={`text-sm font-medium ${statusStyle.textColor} flex items-start gap-2`}>
                      <span className="mt-1">•</span>
                      <span>{action}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* ML Probabilities */}
            <div className="grid grid-cols-3 gap-3 mt-4">
              <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                <p className="text-xs text-gray-600 mb-1">Prob. AMAN</p>
                <p className="text-lg font-bold text-green-600">
                  {mlStatus.probabilities.aman}%
                </p>
              </div>
              <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                <p className="text-xs text-gray-600 mb-1">Prob. WASPADA</p>
                <p className="text-lg font-bold text-yellow-600">
                  {mlStatus.probabilities.waspada}%
                </p>
              </div>
              <div className="bg-white bg-opacity-60 rounded-lg p-3 text-center">
                <p className="text-xs text-gray-600 mb-1">Prob. BAHAYA</p>
                <p className="text-lg font-bold text-red-600">
                  {mlStatus.probabilities.bahaya}%
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Sensor Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
          {/* Amonia Card */}
          <div className="bg-white rounded-2xl shadow-xl p-6 hover:shadow-2xl transition">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-purple-100 rounded-xl">
                <Droplets className="text-purple-600" size={32} />
              </div>
              <TrendingUp className="text-gray-400" size={20} />
            </div>
            <p className="text-gray-500 text-sm font-medium mb-1">Kadar Amonia</p>
            <p className="text-4xl font-bold text-gray-800 mb-2">
              {currentData ? currentData.amonia.toFixed(0) : '-'}
            </p>
            <p className="text-sm text-gray-500">Raw Value (MQ-135)</p>
            <div className="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full ${currentData && currentData.amonia > 100 ? 'bg-red-500' : currentData && currentData.amonia > 50 ? 'bg-yellow-500' : 'bg-green-500'}`}
                style={{ width: `${Math.min((currentData?.amonia || 0) / 150 * 100, 100)}%` }}
              ></div>
            </div>
          </div>

          {/* Suhu Card */}
          <div className="bg-white rounded-2xl shadow-xl p-6 hover:shadow-2xl transition">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-orange-100 rounded-xl">
                <Thermometer className="text-orange-600" size={32} />
              </div>
              <TrendingUp className="text-gray-400" size={20} />
            </div>
            <p className="text-gray-500 text-sm font-medium mb-1">Suhu Air</p>
            <p className="text-4xl font-bold text-gray-800 mb-2">
              {currentData ? currentData.suhu.toFixed(1) : '-'}°C
            </p>
            <p className="text-sm text-gray-500">Optimal: 26-30°C</p>
            <div className="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-400 to-red-400"
                style={{ width: `${Math.min((currentData?.suhu || 0) / 40 * 100, 100)}%` }}
              ></div>
            </div>
          </div>

          {/* Kelembaban Card */}
          <div className="bg-white rounded-2xl shadow-xl p-6 hover:shadow-2xl transition">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-cyan-100 rounded-xl">
                <Wind className="text-cyan-600" size={32} />
              </div>
              <TrendingUp className="text-gray-400" size={20} />
            </div>
            <p className="text-gray-500 text-sm font-medium mb-1">Kelembaban</p>
            <p className="text-4xl font-bold text-gray-800 mb-2">
              {currentData ? currentData.kelembaban.toFixed(1) : '-'}%
            </p>
            <p className="text-sm text-gray-500">Optimal: 60-80%</p>
            <div className="mt-4 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-cyan-500"
                style={{ width: `${currentData?.kelembaban || 0}%` }}
              ></div>
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="bg-white rounded-2xl shadow-xl p-6">
          <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center gap-2">
            <TrendingUp className="text-blue-600" size={24} />
            Trend Data (25 Pembacaan Terakhir)
          </h3>

          {historicalData.length > 0 ? (
            <div className="space-y-6">
              <div>
                <p className="text-sm font-semibold text-gray-600 mb-3">Kadar Amonia</p>
                <ResponsiveContainer width="100%" height={200}>
                  <LineChart data={historicalData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="time" stroke="#6b7280" style={{ fontSize: '12px' }} />
                    <YAxis stroke="#6b7280" style={{ fontSize: '12px' }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="amonia" stroke="#8b5cf6" strokeWidth={3} dot={{ fill: '#8b5cf6', r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div>
                <p className="text-sm font-semibold text-gray-600 mb-3">Suhu & Kelembaban</p>
                <ResponsiveContainer width="100%" height={200}>
                  <LineChart data={historicalData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="time" stroke="#6b7280" style={{ fontSize: '12px' }} />
                    <YAxis stroke="#6b7280" style={{ fontSize: '12px' }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="suhu" stroke="#f97316" strokeWidth={2} name="Suhu (°C)" />
                    <Line type="monotone" dataKey="kelembaban" stroke="#06b6d4" strokeWidth={2} name="Kelembaban (%)" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <Activity className="mx-auto mb-4 text-gray-400" size={48} />
              <p>Belum ada data historis...</p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="mt-6 bg-white rounded-2xl shadow-xl p-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-center">
            <div>
              <p className="text-sm text-gray-500">Data Source</p>
              <p className="text-lg font-semibold text-gray-800">ThingSpeak IoT</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">ML Backend</p>
              <p className={`text-lg font-semibold ${mlConnected ? 'text-green-600' : 'text-red-600'}`}>
                {mlConnected ? '✓ Connected' : '✗ Disconnected'}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Interval Update</p>
              <p className="text-lg font-semibold text-gray-800">30 Detik</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Device</p>
              <p className="text-lg font-semibold text-gray-800">ESP32 + MQ-135</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AmmoniaDashboard;