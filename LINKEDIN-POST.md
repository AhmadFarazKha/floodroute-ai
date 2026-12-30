A rescue truck following an ordinary dry map would drive into 2.18 metres of flood water. I measured that today, then built the tool that prevents it.

FloodRoute AI turns a drone survey into the three decisions rescue teams actually need: where the water is and how deep, which village to rescue first, and which route the truck can safely drive.

How it works: NDWI + MNDWI spectral fusion gives a water probability per tile, disagreement between the two indices becomes an uncertainty signal, villages are ranked by people exposed x depth, and an A* planner routes with depth cost and a hard vehicle limit. When the village itself sits under deep water, it does not fake a route — it stages the truck at the closest reachable dry tile and hands the last stretch to boats.

Measured on a seeded synthetic survey (labelled honestly, wet-soil false alarms included): detection F1 0.911, depth error 0.074 m, 0.772 km2 flooded, 1.2 km of road under water. Safe route: deepest water 0.571 m plus a 275 m boat stretch, versus 2.183 m on the naive route. 30/30 tests pass, pure Python, offline, ~57 ms.

Most flood demos stop at a blue map. The scarce skill here is the decision layer after the map: uncertainty-aware prioritisation and depth-safe routing that knows when to switch vehicles.

Code, maps and demo videos: https://github.com/AhmadFarazKha/floodroute-ai

I'm Ahmad Faraz Khan, a Senior Full-Stack AI Engineer in Islamabad/Rawalpindi, Pakistan, open to AI Engineer, Computer Vision and Machine Learning roles — on-site in Pakistan and remote worldwide.

#ComputerVision #DroneAI #FloodMapping #DisasterResponse #RemoteSensing #NDWI #GeospatialAI #AStar #Python #AIEngineer #MachineLearning #ArtificialIntelligence #EdgeAI #BuildInPublic #OpenSource #HumanitarianTech #SmartCities #RemoteJobs #PakistanTech #Islamabad
