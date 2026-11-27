import { ThermalEvent } from '../types';
import { evaluateThermalEvent } from '../lib/evaluation';
import { FACILITIES } from './facilities';

const facilityMap = new Map(FACILITIES.map((f) => [f.id, f]));

const RAW_THERMAL_EVENTS: ThermalEvent[] = [
  // --- HERO EVENT ---
  {
    id: 'evt_hero_dahej_892',
    sourceEventId: 'VIIRS_N20_20260910_T1422_PX892',
    latitude: 21.7155,
    longitude: 72.5842,
    observedAt: '2026-09-10T14:22:00Z',
    ingestedAt: '2026-09-10T14:28:15Z',
    thermalIntensity: 114.6, // FRP MW
    brightnessTemperature: 368.4, // Kelvin
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_NARMADA',
    facilityName: 'Narmada Petrochemical Complex',
    facilityDistanceKm: 0.18,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.12,
    persistence7d: 7,
    persistence30d: 26,
    persistence90d: 78,
    dayNightRatio: 0.88, // strong nighttime flaring pattern
    classification: 'GAS_FLARE',
    classificationConfidence: 0.93,
    isAnomaly: true,
    baselineValue: 12.4,
    baselineDeviation: 3.87,
    riskScore: 89,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'baseline_deviation',
        label: 'Baseline Deviation (3.9x)',
        value: '3.87x',
        impact: 0.38,
        direction: 'positive',
        description: 'Detections are nearly 4× above historical facility baseline (12.4 avg/wk vs 48 current).'
      },
      {
        name: 'night_ratio',
        label: 'Nighttime Overpass Ratio',
        value: '88% Night',
        impact: 0.28,
        direction: 'positive',
        description: 'Heavy concentration during nighttime VIIRS overpasses strongly correlates with operational off-gas combustion.'
      },
      {
        name: 'osm_facility_dist',
        label: 'Proximity to Petrochemical Unit',
        value: '180m',
        impact: 0.22,
        direction: 'positive',
        description: 'Direct spatial coincidence (<200m) with registered ethylene cracker flaring stack.'
      },
      {
        name: 'thermal_intensity_frp',
        label: 'Fire Radiative Power (FRP)',
        value: '114.6 MW',
        impact: 0.19,
        direction: 'positive',
        description: 'Thermal radiance intensity is in the top 1st percentile for regional industrial flares.'
      },
      {
        name: 'ndvi_vegetation_index',
        label: 'Surrounding NDVI Index',
        value: '0.12 (Impervious)',
        impact: -0.15,
        direction: 'negative',
        description: 'Sparse vegetation and industrial hardscape rule out agricultural residue burn.'
      }
    ],
    riskContributions: {
      thermalIntensity: 88,
      persistence: 92,
      baselineDeviation: 95,
      facilityProximity: 96,
      spatialExpansion: 64,
      satelliteEvidence: 78,
      classifierConfidence: 93
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 114.6,
        brightnessTi4: 368.4,
        brightnessT31: 304.2,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Narmada Petrochemical Complex',
        distanceKm: 0.18,
        facilityType: 'Petrochemical / Ethylene Plant'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial infrastructure',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.12,
        opticalChange: 'Localized smoke plume & optical SWIR change over Flare Stack #3',
        acquisitionDate: '2026-09-09T05:38:00Z',
        cloudCoverPercent: 4.2
      }
    }
  },

  // --- CRITICAL 2: Hazira Blast Furnace Scrap Fire ---
  {
    id: 'evt_hazira_419',
    sourceEventId: 'VIIRS_SNPP_20260910_T0940_PX419',
    latitude: 21.1198,
    longitude: 72.6495,
    observedAt: '2026-09-10T09:40:00Z',
    ingestedAt: '2026-09-10T09:46:10Z',
    thermalIntensity: 142.0,
    brightnessTemperature: 374.8,
    confidence: 'high',
    dayNight: 'D',
    facilityId: 'FAC_HAZIRA',
    facilityName: 'Hazira Coastal Industrial & Steel Complex',
    facilityDistanceKm: 0.22,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.08,
    persistence7d: 5,
    persistence30d: 14,
    persistence90d: 38,
    dayNightRatio: 0.42,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.89,
    isAnomaly: true,
    baselineValue: 16.0,
    baselineDeviation: 2.59,
    riskScore: 86,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'thermal_intensity_frp',
        label: 'Extreme Thermal Output (142 MW)',
        value: '142.0 MW',
        impact: 0.42,
        direction: 'positive',
        description: 'Exceeds standard blast furnace operational ceiling, indicating uncontrolled combustion in yard.'
      },
      {
        name: 'spatial_expansion',
        label: 'Multi-Pixel Thermal Footprint',
        value: '3 contiguous pixels',
        impact: 0.29,
        direction: 'positive',
        description: 'Cluster expansion indicates outward flame spread beyond primary processing containment.'
      },
      {
        name: 'daytime_anomaly',
        label: 'Sudden Daytime Ignition',
        value: 'Daytime Peak',
        impact: 0.21,
        direction: 'positive',
        description: 'Abrupt emergence during working shift differs from scheduled overnight furnace venting.'
      }
    ],
    riskContributions: {
      thermalIntensity: 96,
      persistence: 74,
      baselineDeviation: 86,
      facilityProximity: 94,
      spatialExpansion: 88,
      satelliteEvidence: 70,
      classifierConfidence: 89
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 142.0,
        brightnessTi4: 374.8,
        brightnessT31: 308.1,
        satellite: 'SNPP',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Hazira Coastal Industrial & Steel Complex',
        distanceKm: 0.22,
        facilityType: 'Heavy Metallurgical Works'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.08,
        opticalChange: 'Dense black particulate plume spreading SE toward estuary',
        acquisitionDate: '2026-09-10T05:32:00Z',
        cloudCoverPercent: 2.1
      }
    }
  },

  // --- CRITICAL 3: Ankleshwar Chemical Storage Fire ---
  {
    id: 'evt_ankleshwar_311',
    sourceEventId: 'VIIRS_N21_20260910_T0512_PX311',
    latitude: 21.6341,
    longitude: 73.0142,
    observedAt: '2026-09-10T05:12:00Z',
    ingestedAt: '2026-09-10T05:18:22Z',
    thermalIntensity: 98.4,
    brightnessTemperature: 362.1,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_ANKLESHWAR',
    facilityName: 'Ankleshwar Chemical & Agrochemical Hub',
    facilityDistanceKm: 0.14,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.15,
    persistence7d: 4,
    persistence30d: 11,
    persistence90d: 29,
    dayNightRatio: 0.55,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.88,
    isAnomaly: true,
    baselineValue: 8.5,
    baselineDeviation: 2.47,
    riskScore: 82,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'baseline_deviation',
        label: 'Surge in Incineration Zone',
        value: '2.47x Baseline',
        impact: 0.36,
        direction: 'positive',
        description: 'Thermal activity over 2.4× weekly baseline for Ankleshwar intermediate chemical block.'
      },
      {
        name: 'high_brightness',
        label: 'Channel I-4 Brightness',
        value: '362.1 K',
        impact: 0.27,
        direction: 'positive',
        description: 'Saturated mid-infrared VIIRS band indicates high temperature chemical solvent combustive reaction.'
      }
    ],
    riskContributions: {
      thermalIntensity: 84,
      persistence: 70,
      baselineDeviation: 88,
      facilityProximity: 98,
      spatialExpansion: 68,
      satelliteEvidence: 65,
      classifierConfidence: 88
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 98.4,
        brightnessTi4: 362.1,
        brightnessT31: 301.9,
        satellite: 'NOAA-21',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Ankleshwar Chemical & Agrochemical Hub',
        distanceKm: 0.14,
        facilityType: 'Chemical Synthesis Estate'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'CLOUD_OBSCURED',
        opticalChange: 'Optical confirmation limited due to 68% localized cloud cover',
        cloudCoverPercent: 68.0
      }
    }
  },

  // --- CRITICAL 4: Panoli Solvent Recovery Unit Incident ---
  {
    id: 'evt_panoli_108',
    sourceEventId: 'VIIRS_N20_20260910_T1340_PX108',
    latitude: 21.5292,
    longitude: 72.9765,
    observedAt: '2026-09-10T13:40:00Z',
    ingestedAt: '2026-09-10T13:47:00Z',
    thermalIntensity: 91.2,
    brightnessTemperature: 358.0,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_PANOLI',
    facilityName: 'Panoli Specialty Chemicals & Pesticides Park',
    facilityDistanceKm: 0.19,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.14,
    persistence7d: 5,
    persistence30d: 12,
    persistence90d: 24,
    dayNightRatio: 0.62,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.86,
    isAnomaly: true,
    baselineValue: 6.2,
    baselineDeviation: 2.82,
    riskScore: 83,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'baseline_deviation',
        label: 'Severe Baseline Anomaly (2.8x)',
        value: '2.82x',
        impact: 0.39,
        direction: 'positive',
        description: 'Facility typically registers <1 detection per 2 days; 5 detections recorded in past 48h.'
      },
      {
        name: 'toxic_proximity',
        label: 'Near Active Chemical Processing',
        value: '190m to Solvent Tanks',
        impact: 0.31,
        direction: 'positive',
        description: 'Immediate threat to adjacent pressurized vessel inventory.'
      }
    ],
    riskContributions: {
      thermalIntensity: 82,
      persistence: 78,
      baselineDeviation: 91,
      facilityProximity: 95,
      spatialExpansion: 60,
      satelliteEvidence: 72,
      classifierConfidence: 86
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 91.2,
        brightnessTi4: 358.0,
        brightnessT31: 299.5,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Panoli Specialty Chemicals & Pesticides Park',
        distanceKm: 0.19,
        facilityType: 'Pesticide Synthesis Park'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.14,
        opticalChange: 'Optical/SWIR change detected near the event via B12/B11 differential',
        acquisitionDate: '2026-09-09T05:38:00Z',
        cloudCoverPercent: 5.1
      }
    }
  },

  // --- CRITICAL 5: Dahej Offgas Flare Surge #2 ---
  {
    id: 'evt_dahej_894',
    sourceEventId: 'VIIRS_SNPP_20260910_T0215_PX894',
    latitude: 21.7180,
    longitude: 72.5860,
    observedAt: '2026-09-10T02:15:00Z',
    ingestedAt: '2026-09-10T02:22:15Z',
    thermalIntensity: 108.2,
    brightnessTemperature: 366.1,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_NARMADA',
    facilityName: 'Narmada Petrochemical Complex',
    facilityDistanceKm: 0.35,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.11,
    persistence7d: 6,
    persistence30d: 22,
    persistence90d: 69,
    dayNightRatio: 0.85,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.94,
    isAnomaly: true,
    baselineValue: 12.4,
    baselineDeviation: 3.55,
    riskScore: 87,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'baseline_deviation',
        label: 'Consecutive Emergency Flaring Event',
        value: '3.55x Baseline',
        impact: 0.37,
        direction: 'positive',
        description: 'Second high-capacity flare detection within 12 hours.'
      }
    ],
    riskContributions: {
      thermalIntensity: 86,
      persistence: 90,
      baselineDeviation: 92,
      facilityProximity: 94,
      spatialExpansion: 62,
      satelliteEvidence: 74,
      classifierConfidence: 94
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 108.2,
        brightnessTi4: 366.1,
        brightnessT31: 302.8,
        satellite: 'SNPP',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Narmada Petrochemical Complex',
        distanceKm: 0.35,
        facilityType: 'Petrochemical / Ethylene Plant'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.11,
        opticalChange: 'Optical flare signature with sustained NIR brightness',
        acquisitionDate: '2026-09-09T05:38:00Z',
        cloudCoverPercent: 4.2
      }
    }
  },

  // --- CRITICAL 6: Gandhar Separator Surge ---
  {
    id: 'evt_gandhar_205',
    sourceEventId: 'VIIRS_N20_20260909_T1812_PX205',
    latitude: 21.8942,
    longitude: 72.8435,
    observedAt: '2026-09-09T18:12:00Z',
    ingestedAt: '2026-09-09T18:19:00Z',
    thermalIntensity: 84.5,
    brightnessTemperature: 355.2,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_GANDHAR',
    facilityName: 'Gandhar Onshore Oil & Natural Gas Field',
    facilityDistanceKm: 0.28,
    landCover: 'Cropland / Industrial Margin (Code 40)',
    ndvi: 0.22,
    persistence7d: 5,
    persistence30d: 16,
    persistence90d: 44,
    dayNightRatio: 0.79,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.91,
    isAnomaly: true,
    baselineValue: 9.0,
    baselineDeviation: 2.75,
    riskScore: 81,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'baseline_deviation',
        label: 'Wellhead Gas Flare Surge',
        value: '2.75x Baseline',
        impact: 0.34,
        direction: 'positive',
        description: 'Sustained emergency depressurization observed across onshore gathering grid.'
      }
    ],
    riskContributions: {
      thermalIntensity: 78,
      persistence: 82,
      baselineDeviation: 89,
      facilityProximity: 91,
      spatialExpansion: 55,
      satelliteEvidence: 70,
      classifierConfidence: 91
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 84.5,
        brightnessTi4: 355.2,
        brightnessT31: 298.0,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Gandhar Onshore Oil & Natural Gas Field',
        distanceKm: 0.28,
        facilityType: 'Gas Gathering Separator Station'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Cropland with industrial enclosure',
        code: 40
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.22,
        opticalChange: 'Gas flare burn pit visible in Sentinel SWIR bands',
        acquisitionDate: '2026-09-08T05:35:00Z',
        cloudCoverPercent: 12.0
      }
    }
  },

  // --- CRITICAL 7: Hazira Scrap Yard Flare/Fire Cluster ---
  {
    id: 'evt_hazira_422',
    sourceEventId: 'VIIRS_N21_20260909_T2130_PX422',
    latitude: 21.1160,
    longitude: 72.6460,
    observedAt: '2026-09-09T21:30:00Z',
    ingestedAt: '2026-09-09T21:36:12Z',
    thermalIntensity: 118.0,
    brightnessTemperature: 369.4,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_HAZIRA',
    facilityName: 'Hazira Coastal Industrial & Steel Complex',
    facilityDistanceKm: 0.30,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.09,
    persistence7d: 5,
    persistence30d: 15,
    persistence90d: 40,
    dayNightRatio: 0.48,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.87,
    isAnomaly: true,
    baselineValue: 16.0,
    baselineDeviation: 2.62,
    riskScore: 84,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'intense_frp',
        label: 'Extreme FRP in Coastal Zone',
        value: '118 MW',
        impact: 0.38,
        direction: 'positive',
        description: 'Persistent high energy emission across multi-sensor passes.'
      }
    ],
    riskContributions: {
      thermalIntensity: 90,
      persistence: 75,
      baselineDeviation: 87,
      facilityProximity: 93,
      spatialExpansion: 80,
      satelliteEvidence: 74,
      classifierConfidence: 87
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 118.0,
        brightnessTi4: 369.4,
        brightnessT31: 305.0,
        satellite: 'NOAA-21',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Hazira Coastal Industrial & Steel Complex',
        distanceKm: 0.30,
        facilityType: 'Heavy Metallurgical Works'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.09,
        opticalChange: 'High SWIR radiance anomaly detected over metallurgical works',
        acquisitionDate: '2026-09-08T05:35:00Z',
        cloudCoverPercent: 1.0
      }
    }
  },

  // --- CRITICAL 8: Wildfire Intrusion near Gir Forest Buffer ---
  {
    id: 'evt_wildfire_gir_08',
    sourceEventId: 'VIIRS_SNPP_20260909_T1015_PX08',
    latitude: 21.2420,
    longitude: 70.9200,
    observedAt: '2026-09-09T10:15:00Z',
    ingestedAt: '2026-09-09T10:22:00Z',
    thermalIntensity: 135.0,
    brightnessTemperature: 367.0,
    confidence: 'high',
    dayNight: 'D',
    landCover: 'Tree cover / Deciduous Forest (Code 10)',
    ndvi: 0.58,
    persistence7d: 2,
    persistence30d: 3,
    persistence90d: 4,
    dayNightRatio: 0.15, // strong daytime progression
    classification: 'WILDFIRE',
    classificationConfidence: 0.95,
    isAnomaly: true,
    baselineValue: 1.2,
    baselineDeviation: 4.80,
    riskScore: 85,
    riskLevel: 'CRITICAL',
    shapFeatures: [
      {
        name: 'high_ndvi_forest',
        label: 'Dense Canopy Forest Cover',
        value: 'NDVI 0.58',
        impact: 0.44,
        direction: 'positive',
        description: 'ESA WorldCover confirms protected teak and dry deciduous forest canopy.'
      },
      {
        name: 'rapid_rate_of_spread',
        label: 'Rapid Perimeter Expansion',
        value: '4 contiguous pixels',
        impact: 0.33,
        direction: 'positive',
        description: 'Active front expanding northeast with dry wind vectors.'
      },
      {
        name: 'no_facility_nearby',
        label: 'Remote Forest Location',
        value: '>35km to nearest plant',
        impact: -0.28,
        direction: 'negative',
        description: 'Rules out any industrial stack or stationary flare origin.'
      }
    ],
    riskContributions: {
      thermalIntensity: 92,
      persistence: 48,
      baselineDeviation: 98,
      facilityProximity: 15,
      spatialExpansion: 96,
      satelliteEvidence: 89,
      classifierConfidence: 95
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 135.0,
        brightnessTi4: 367.0,
        brightnessT31: 306.0,
        satellite: 'SNPP',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'NOT_IDENTIFIED',
        distanceKm: 38.5
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Protected Forest / Woodland',
        code: 10
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.58,
        opticalChange: 'Severe burn scar in SWIR 12/8A ratio; smoke front length 2.4km',
        acquisitionDate: '2026-09-09T05:32:00Z',
        cloudCoverPercent: 0.5
      }
    }
  },

  // --- HIGH RISK EVENTS (Selection of realistic high-risk events) ---
  {
    id: 'evt_jamnagar_601',
    sourceEventId: 'VIIRS_N20_20260910_T1215_PX601',
    latitude: 22.3575,
    longitude: 69.8655,
    observedAt: '2026-09-10T12:15:00Z',
    ingestedAt: '2026-09-10T12:21:00Z',
    thermalIntensity: 78.4,
    brightnessTemperature: 352.0,
    confidence: 'high',
    dayNight: 'D',
    facilityId: 'FAC_JAMNAGAR',
    facilityName: 'Jamnagar Mega Refinery & Petrochemicals',
    facilityDistanceKm: 0.25,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.10,
    persistence7d: 7,
    persistence30d: 28,
    persistence90d: 85,
    dayNightRatio: 0.72,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.92,
    isAnomaly: true,
    baselineValue: 42.0,
    baselineDeviation: 1.53,
    riskScore: 71,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'routine_refinery_flaring',
        label: 'Refinery Process Stack',
        value: '250m Proximity',
        impact: 0.32,
        direction: 'positive',
        description: 'Consistent with ground flare unit under continuous operation.'
      }
    ],
    riskContributions: {
      thermalIntensity: 74,
      persistence: 88,
      baselineDeviation: 62,
      facilityProximity: 92,
      spatialExpansion: 45,
      satelliteEvidence: 68,
      classifierConfidence: 92
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 78.4,
        brightnessTi4: 352.0,
        brightnessT31: 300.0,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Jamnagar Mega Refinery & Petrochemicals',
        distanceKm: 0.25,
        facilityType: 'Refinery'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.10,
        opticalChange: 'Known flare stack short-wave infrared reflection',
        acquisitionDate: '2026-09-08T05:30:00Z',
        cloudCoverPercent: 8.0
      }
    }
  },
  {
    id: 'evt_alang_332',
    sourceEventId: 'VIIRS_SNPP_20260910_T0715_PX332',
    latitude: 21.4135,
    longitude: 72.1865,
    observedAt: '2026-09-10T07:15:00Z',
    ingestedAt: '2026-09-10T07:22:00Z',
    thermalIntensity: 64.8,
    brightnessTemperature: 348.5,
    confidence: 'high',
    dayNight: 'D',
    facilityId: 'FAC_ALANG',
    facilityName: 'Alang Industrial Ship Dismantling Yard',
    facilityDistanceKm: 0.15,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.06,
    persistence7d: 6,
    persistence30d: 22,
    persistence90d: 65,
    dayNightRatio: 0.22,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.84,
    isAnomaly: true,
    baselineValue: 18.0,
    baselineDeviation: 1.47,
    riskScore: 65,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'cutting_torch_cluster',
        label: 'Industrial Dismantling Zone',
        value: 'Plot 48',
        impact: 0.30,
        direction: 'positive',
        description: 'Persistent multi-point torch cutting thermal clusters.'
      }
    ],
    riskContributions: {
      thermalIntensity: 62,
      persistence: 78,
      baselineDeviation: 59,
      facilityProximity: 94,
      spatialExpansion: 52,
      satelliteEvidence: 60,
      classifierConfidence: 84
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 64.8,
        brightnessTi4: 348.5,
        brightnessT31: 298.0,
        satellite: 'SNPP',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Alang Industrial Ship Dismantling Yard',
        distanceKm: 0.15,
        facilityType: 'Heavy Scrapping Yard'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial coastal',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.06,
        acquisitionDate: '2026-09-08T05:32:00Z',
        cloudCoverPercent: 2.0
      }
    }
  },
  {
    id: 'evt_ankleshwar_315',
    sourceEventId: 'VIIRS_N20_20260909_T1418_PX315',
    latitude: 21.6310,
    longitude: 73.0110,
    observedAt: '2026-09-09T14:18:00Z',
    ingestedAt: '2026-09-09T14:24:00Z',
    thermalIntensity: 72.0,
    brightnessTemperature: 350.2,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_ANKLESHWAR',
    facilityName: 'Ankleshwar Chemical & Agrochemical Hub',
    facilityDistanceKm: 0.20,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.14,
    persistence7d: 5,
    persistence30d: 14,
    persistence90d: 32,
    dayNightRatio: 0.65,
    classification: 'INDUSTRIAL_FIRE',
    classificationConfidence: 0.85,
    isAnomaly: true,
    baselineValue: 8.5,
    baselineDeviation: 2.10,
    riskScore: 74,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'elevated_frp',
        label: 'Night Incineration Signature',
        value: '72 MW',
        impact: 0.31,
        direction: 'positive',
        description: 'Incinerator operating significantly over permit baseline.'
      }
    ],
    riskContributions: {
      thermalIntensity: 70,
      persistence: 72,
      baselineDeviation: 78,
      facilityProximity: 96,
      spatialExpansion: 50,
      satelliteEvidence: 65,
      classifierConfidence: 85
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 72.0,
        brightnessTi4: 350.2,
        brightnessT31: 297.4,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Ankleshwar Chemical & Agrochemical Hub',
        distanceKm: 0.20,
        facilityType: 'Chemical Synthesis Estate'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.14,
        acquisitionDate: '2026-09-07T05:38:00Z',
        cloudCoverPercent: 14.0
      }
    }
  },
  {
    id: 'evt_vadodara_512',
    sourceEventId: 'VIIRS_N21_20260910_T0230_PX512',
    latitude: 22.3860,
    longitude: 73.1265,
    observedAt: '2026-09-10T02:30:00Z',
    ingestedAt: '2026-09-10T02:36:00Z',
    thermalIntensity: 62.4,
    brightnessTemperature: 346.0,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_VADODARA',
    facilityName: 'Vadodara Refinery & Polymer Works',
    facilityDistanceKm: 0.22,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.16,
    persistence7d: 6,
    persistence30d: 24,
    persistence90d: 70,
    dayNightRatio: 0.81,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.90,
    isAnomaly: false,
    baselineValue: 22.0,
    baselineDeviation: 1.18,
    riskScore: 63,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'refinery_flaring',
        label: 'FCC Flaring Unit',
        value: '220m Proximity',
        impact: 0.29,
        direction: 'positive',
        description: 'Within normal bounds for refinery turnaround cycle.'
      }
    ],
    riskContributions: {
      thermalIntensity: 60,
      persistence: 82,
      baselineDeviation: 42,
      facilityProximity: 95,
      spatialExpansion: 40,
      satelliteEvidence: 65,
      classifierConfidence: 90
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 62.4,
        brightnessTi4: 346.0,
        brightnessT31: 296.0,
        satellite: 'NOAA-21',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Vadodara Refinery & Polymer Works',
        distanceKm: 0.22,
        facilityType: 'Refinery'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.16,
        acquisitionDate: '2026-09-08T05:32:00Z',
        cloudCoverPercent: 5.0
      }
    }
  },

  // --- AGRICULTURAL BURNING EVENTS (Rural Gujarat / Kheda / Anand Paddy Fields) ---
  {
    id: 'evt_agri_anand_101',
    sourceEventId: 'VIIRS_SNPP_20260909_T1140_PX101',
    latitude: 22.5640,
    longitude: 72.9280,
    observedAt: '2026-09-09T11:40:00Z',
    ingestedAt: '2026-09-09T11:46:00Z',
    thermalIntensity: 28.5,
    brightnessTemperature: 334.0,
    confidence: 'nominal',
    dayNight: 'D',
    landCover: 'Cropland / Irrigated Agriculture (Code 40)',
    ndvi: 0.46,
    persistence7d: 1,
    persistence30d: 2,
    persistence90d: 3,
    dayNightRatio: 0.08,
    classification: 'AGRICULTURAL_BURNING',
    classificationConfidence: 0.94,
    isAnomaly: false,
    baselineValue: 5.0,
    baselineDeviation: 0.85,
    riskScore: 28,
    riskLevel: 'LOW',
    shapFeatures: [
      {
        name: 'cropland_landcover',
        label: 'ESA WorldCover Cropland Class',
        value: 'Class 40 (Cropland)',
        impact: 0.46,
        direction: 'positive',
        description: 'Direct alignment with post-harvest paddy residue stubble burn.'
      },
      {
        name: 'daytime_ephemeral',
        label: 'Single Overpass Ephemeral Burn',
        value: 'Persistence: 1 day',
        impact: 0.32,
        direction: 'positive',
        description: 'Zero nighttime persistence; burns out within 2 hours.'
      }
    ],
    riskContributions: {
      thermalIntensity: 25,
      persistence: 12,
      baselineDeviation: 20,
      facilityProximity: 8,
      spatialExpansion: 35,
      satelliteEvidence: 75,
      classifierConfidence: 94
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 28.5,
        brightnessTi4: 334.0,
        brightnessT31: 295.0,
        satellite: 'SNPP',
        confidence: 'nominal',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'NOT_IDENTIFIED',
        distanceKm: 18.2
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Cropland',
        code: 40
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.46,
        opticalChange: 'Charred field parcel visible in Sentinel-2 B12/B8 composite',
        acquisitionDate: '2026-09-08T05:32:00Z',
        cloudCoverPercent: 2.0
      }
    }
  },
  {
    id: 'evt_agri_kheda_102',
    sourceEventId: 'VIIRS_N20_20260910_T1115_PX102',
    latitude: 22.7510,
    longitude: 72.6840,
    observedAt: '2026-09-10T11:15:00Z',
    ingestedAt: '2026-09-10T11:21:00Z',
    thermalIntensity: 31.0,
    brightnessTemperature: 336.5,
    confidence: 'nominal',
    dayNight: 'D',
    landCover: 'Cropland (Code 40)',
    ndvi: 0.42,
    persistence7d: 1,
    persistence30d: 2,
    persistence90d: 2,
    dayNightRatio: 0.05,
    classification: 'AGRICULTURAL_BURNING',
    classificationConfidence: 0.92,
    isAnomaly: false,
    baselineValue: 6.0,
    baselineDeviation: 0.90,
    riskScore: 26,
    riskLevel: 'LOW',
    shapFeatures: [
      {
        name: 'cropland',
        label: 'Post-Harvest Field',
        value: 'Kheda Agricultural Basin',
        impact: 0.44,
        direction: 'positive',
        description: 'Characteristic seasonal crop stubble clearing.'
      }
    ],
    riskContributions: {
      thermalIntensity: 28,
      persistence: 10,
      baselineDeviation: 18,
      facilityProximity: 10,
      spatialExpansion: 30,
      satelliteEvidence: 72,
      classifierConfidence: 92
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 31.0,
        brightnessTi4: 336.5,
        brightnessT31: 296.0,
        satellite: 'NOAA-20',
        confidence: 'nominal',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'NOT_IDENTIFIED',
        distanceKm: 22.0
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Cropland',
        code: 40
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.42,
        acquisitionDate: '2026-09-08T05:32:00Z',
        cloudCoverPercent: 3.0
      }
    }
  },

  // --- MINING & KILN EVENTS (Morbi, Kutch, Jamnagar Quarries) ---
  {
    id: 'evt_morbi_801',
    sourceEventId: 'VIIRS_N20_20260910_T1100_PX801',
    latitude: 22.8145,
    longitude: 70.8380,
    observedAt: '2026-09-10T11:00:00Z',
    ingestedAt: '2026-09-10T11:06:00Z',
    thermalIntensity: 38.0,
    brightnessTemperature: 339.2,
    confidence: 'high',
    dayNight: 'D',
    facilityId: 'FAC_MORBI',
    facilityName: 'Morbi Ceramic Kiln Cluster & Clinker',
    facilityDistanceKm: 0.32,
    landCover: 'Bare / Industrial hardscape (Code 60)',
    ndvi: 0.08,
    persistence7d: 7,
    persistence30d: 30,
    persistence90d: 90,
    dayNightRatio: 0.52,
    classification: 'MINING',
    classificationConfidence: 0.88,
    isAnomaly: false,
    baselineValue: 55.0,
    baselineDeviation: 1.02,
    riskScore: 35,
    riskLevel: 'MODERATE',
    shapFeatures: [
      {
        name: 'kiln_cluster',
        label: 'Ceramic Kiln Zone',
        value: 'Industrial Clinker Estate',
        impact: 0.40,
        direction: 'positive',
        description: 'Continuous continuous-roller kiln exhaust baseline.'
      }
    ],
    riskContributions: {
      thermalIntensity: 35,
      persistence: 85,
      baselineDeviation: 15,
      facilityProximity: 88,
      spatialExpansion: 30,
      satelliteEvidence: 65,
      classifierConfidence: 88
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 38.0,
        brightnessTi4: 339.2,
        brightnessT31: 298.0,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Morbi Ceramic Kiln Cluster & Clinker',
        distanceKm: 0.32,
        facilityType: 'Ceramic Works'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Bare / industrial',
        code: 60
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.08,
        acquisitionDate: '2026-09-08T05:30:00Z',
        cloudCoverPercent: 1.0
      }
    }
  },
  {
    id: 'evt_khavda_702',
    sourceEventId: 'VIIRS_SNPP_20260908_T1520_PX702',
    latitude: 23.8520,
    longitude: 69.7220,
    observedAt: '2026-09-08T15:20:00Z',
    ingestedAt: '2026-09-08T15:26:00Z',
    thermalIntensity: 22.0,
    brightnessTemperature: 331.0,
    confidence: 'nominal',
    dayNight: 'D',
    facilityId: 'FAC_KHAVDA',
    facilityName: 'Khavda Lignite Mine & Mineral Works',
    facilityDistanceKm: 0.26,
    landCover: 'Bare / Sparse vegetation (Code 60)',
    ndvi: 0.04,
    persistence7d: 4,
    persistence30d: 14,
    persistence90d: 45,
    dayNightRatio: 0.44,
    classification: 'MINING',
    classificationConfidence: 0.91,
    isAnomaly: false,
    baselineValue: 14.0,
    baselineDeviation: 0.94,
    riskScore: 28,
    riskLevel: 'LOW',
    shapFeatures: [
      {
        name: 'open_pit_mining',
        label: 'Lignite Quarry Outcrop',
        value: 'Kutch Pit #2',
        impact: 0.42,
        direction: 'positive',
        description: 'Low-temperature smoldering typical of exposed coal seams.'
      }
    ],
    riskContributions: {
      thermalIntensity: 20,
      persistence: 55,
      baselineDeviation: 12,
      facilityProximity: 85,
      spatialExpansion: 25,
      satelliteEvidence: 60,
      classifierConfidence: 91
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 22.0,
        brightnessTi4: 331.0,
        brightnessT31: 293.0,
        satellite: 'SNPP',
        confidence: 'nominal',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Khavda Lignite Mine & Mineral Works',
        distanceKm: 0.26,
        facilityType: 'Open-cast Quarry'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Bare / gravel',
        code: 60
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.04,
        acquisitionDate: '2026-09-06T05:28:00Z',
        cloudCoverPercent: 0.0
      }
    }
  },

  // --- MODERATE RISK EVENTS (Power Stations, Normal Flares) ---
  {
    id: 'evt_mundra_910',
    sourceEventId: 'VIIRS_N20_20260909_T2350_PX910',
    latitude: 22.8355,
    longitude: 69.5225,
    observedAt: '2026-09-09T23:50:00Z',
    ingestedAt: '2026-09-09T23:56:00Z',
    thermalIntensity: 46.2,
    brightnessTemperature: 341.0,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_MUNDRA',
    facilityName: 'Mundra Ultra Mega Power & Energy Station',
    facilityDistanceKm: 0.24,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.07,
    persistence7d: 7,
    persistence30d: 30,
    persistence90d: 90,
    dayNightRatio: 0.60,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.86,
    isAnomaly: false,
    baselineValue: 28.0,
    baselineDeviation: 1.05,
    riskScore: 45,
    riskLevel: 'MODERATE',
    shapFeatures: [
      {
        name: 'thermal_power_flue',
        label: 'Stationary Boiler Flue',
        value: 'Boiler Unit #4 Stack',
        impact: 0.35,
        direction: 'positive',
        description: 'Within historical baselines for super-critical coal operations.'
      }
    ],
    riskContributions: {
      thermalIntensity: 42,
      persistence: 88,
      baselineDeviation: 20,
      facilityProximity: 92,
      spatialExpansion: 35,
      satelliteEvidence: 68,
      classifierConfidence: 86
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 46.2,
        brightnessTi4: 341.0,
        brightnessT31: 296.0,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Mundra Ultra Mega Power & Energy Station',
        distanceKm: 0.24,
        facilityType: 'Thermal Power Station'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.07,
        acquisitionDate: '2026-09-07T05:30:00Z',
        cloudCoverPercent: 2.0
      }
    }
  },
  {
    id: 'evt_dahej_lng_014',
    sourceEventId: 'VIIRS_N21_20260907_T2110_PX014',
    latitude: 21.6852,
    longitude: 72.5225,
    observedAt: '2026-09-07T21:10:00Z',
    ingestedAt: '2026-09-07T21:16:00Z',
    thermalIntensity: 21.4,
    brightnessTemperature: 332.0,
    confidence: 'nominal',
    dayNight: 'N',
    facilityId: 'FAC_DAHEJ_LNG',
    facilityName: 'Dahej Marine LNG & Cryogenic Terminal',
    facilityDistanceKm: 0.18,
    landCover: 'Built-up port infrastructure (Code 50)',
    ndvi: 0.05,
    persistence7d: 4,
    persistence30d: 12,
    persistence90d: 36,
    dayNightRatio: 0.75,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.92,
    isAnomaly: false,
    baselineValue: 4.5,
    baselineDeviation: 0.93,
    riskScore: 24,
    riskLevel: 'LOW',
    shapFeatures: [
      {
        name: 'boil_off_gas',
        label: 'Cryogenic Terminal Flare',
        value: 'Marine Berth BOG Stack',
        impact: 0.38,
        direction: 'positive',
        description: 'Standard low-volume pressure bleed during tanker offloading.'
      }
    ],
    riskContributions: {
      thermalIntensity: 18,
      persistence: 50,
      baselineDeviation: 10,
      facilityProximity: 90,
      spatialExpansion: 20,
      satelliteEvidence: 65,
      classifierConfidence: 92
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 21.4,
        brightnessTi4: 332.0,
        brightnessT31: 292.0,
        satellite: 'NOAA-21',
        confidence: 'nominal',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Dahej Marine LNG & Cryogenic Terminal',
        distanceKm: 0.18,
        facilityType: 'LNG Terminal'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up port',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.05,
        acquisitionDate: '2026-09-07T05:38:00Z',
        cloudCoverPercent: 8.0
      }
    }
  },

  // Additional realistic events to fill our dataset across various days/locations
  {
    id: 'evt_dahej_888',
    sourceEventId: 'VIIRS_N20_20260906_T1430_PX888',
    latitude: 21.7135,
    longitude: 72.5815,
    observedAt: '2026-09-06T14:30:00Z',
    ingestedAt: '2026-09-06T14:36:00Z',
    thermalIntensity: 76.5,
    brightnessTemperature: 354.0,
    confidence: 'high',
    dayNight: 'N',
    facilityId: 'FAC_NARMADA',
    facilityName: 'Narmada Petrochemical Complex',
    facilityDistanceKm: 0.12,
    landCover: 'Built-up industrial (Code 50)',
    ndvi: 0.12,
    persistence7d: 5,
    persistence30d: 20,
    persistence90d: 65,
    dayNightRatio: 0.86,
    classification: 'GAS_FLARE',
    classificationConfidence: 0.91,
    isAnomaly: true,
    baselineValue: 12.4,
    baselineDeviation: 2.80,
    riskScore: 78,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'baseline_anomaly',
        label: 'Pre-Incident Flare Rise',
        value: '2.8x Baseline',
        impact: 0.32,
        direction: 'positive',
        description: 'First sign of pressure build-up in primary cracker line.'
      }
    ],
    riskContributions: {
      thermalIntensity: 74,
      persistence: 82,
      baselineDeviation: 80,
      facilityProximity: 96,
      spatialExpansion: 55,
      satelliteEvidence: 70,
      classifierConfidence: 91
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 76.5,
        brightnessTi4: 354.0,
        brightnessT31: 299.0,
        satellite: 'NOAA-20',
        confidence: 'high',
        dayNight: 'N'
      },
      osmInfrastructure: {
        status: 'IDENTIFIED',
        facilityName: 'Narmada Petrochemical Complex',
        distanceKm: 0.12,
        facilityType: 'Petrochemical / Ethylene Plant'
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Built-up industrial',
        code: 50
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.12,
        acquisitionDate: '2026-09-05T05:38:00Z',
        cloudCoverPercent: 6.0
      }
    }
  },
  {
    id: 'evt_wildfire_dangs_15',
    sourceEventId: 'VIIRS_N21_20260908_T0950_PX15',
    latitude: 20.8240,
    longitude: 73.6820,
    observedAt: '2026-09-08T09:50:00Z',
    ingestedAt: '2026-09-08T09:56:00Z',
    thermalIntensity: 68.0,
    brightnessTemperature: 345.0,
    confidence: 'high',
    dayNight: 'D',
    landCover: 'Tree cover (Code 10)',
    ndvi: 0.62,
    persistence7d: 2,
    persistence30d: 2,
    persistence90d: 3,
    dayNightRatio: 0.10,
    classification: 'WILDFIRE',
    classificationConfidence: 0.93,
    isAnomaly: true,
    baselineValue: 0.8,
    baselineDeviation: 3.50,
    riskScore: 76,
    riskLevel: 'HIGH',
    shapFeatures: [
      {
        name: 'dangs_forest_scrub',
        label: 'Protected Hill Reserve',
        value: 'Dense Forest',
        impact: 0.40,
        direction: 'positive',
        description: 'Slope fire spreading up ridge line.'
      }
    ],
    riskContributions: {
      thermalIntensity: 65,
      persistence: 40,
      baselineDeviation: 85,
      facilityProximity: 10,
      spatialExpansion: 85,
      satelliteEvidence: 85,
      classifierConfidence: 93
    },
    evidence: {
      firmsViirs: {
        status: 'AVAILABLE',
        frp: 68.0,
        brightnessTi4: 345.0,
        brightnessT31: 298.0,
        satellite: 'NOAA-21',
        confidence: 'high',
        dayNight: 'D'
      },
      osmInfrastructure: {
        status: 'NOT_IDENTIFIED',
        distanceKm: 42.0
      },
      worldCover: {
        status: 'AVAILABLE',
        landCoverClass: 'Protected Forest',
        code: 10
      },
      sentinel2: {
        status: 'AVAILABLE',
        ndvi: 0.62,
        acquisitionDate: '2026-09-07T05:32:00Z',
        cloudCoverPercent: 8.0
      }
    }
  }
];

// All events evaluated dynamically through deterministic Anomaly and Risk Engines
export const THERMAL_EVENTS: ThermalEvent[] = RAW_THERMAL_EVENTS.map((evt) =>
  evaluateThermalEvent(evt, evt.facilityId ? facilityMap.get(evt.facilityId) : undefined)
);

