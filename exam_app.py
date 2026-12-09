#!/usr/bin/env python3
"""
Practice exam trainer. One question at a time, graded immediately.

Run:      python3 exam_app.py
Needs:    flashcards.csv in the same folder (front,back,tags, no header)

While answering:
  Type your answer over as many lines as you like, then press Enter on a
  blank line to submit.
  \\hint        show a hint for every rubric point in this question (free)
  \\hint-N      show the hint for rubric point N only
  \\quit        end the session and see the summary

After grading:
  \\more-N      show an explanation for rubric point N (earned or missed)
  \\override-N flip rubric point N between earned and missed
  \\override-score X set the question's total score directly (0 to max)
  Enter        go to the next question
  \\quit        end the session

Output:   results.csv in the same folder is appended after every graded answer.

Mix: each block of 6 questions has 3 short answer, 2 definition, 1 long answer.

Grading:
  Short and long answers use a rubric. Each rubric point has a point value and
  a regular expression that is matched against the answer. Points are earned
  for each matched point, and the total is capped at the question maximum.
  Definitions are graded by keyword coverage against the flashcard back: full
  credit at 60% of the key words, scaled below that.
  Verdicts: 90% or more = FULL CREDIT, 50% or more = PARTIAL CREDIT,
  otherwise INSUFFICIENT.
"""
import csv
import math
import os
import random
import re
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FLASHCARDS = os.path.join(HERE, "flashcards.csv")
RESULTS = os.path.join(HERE, "results.csv")
BLOCK = ["sa", "sa", "sa", "def", "def", "la"]
DEF_MAX = 5.0

CMD_QUIT = "\\quit"
CMD_HINT = "\\hint"
CMD_MORE = "\\more"
CMD_REVIEW = "\\review"

# ----------------------------------------------------------------------------
# Question bank
# Each rubric point is a tuple: (label, points, regex, hint, more)
#   label:  what the point checks for (shown in feedback)
#   points: value of the point
#   regex:  matched against the lowercased, whitespace-normalized answer
#   hint:   nudge shown with \hint; does not give the answer
#   more:   explanation shown with \more-N after grading
# Point numbers shown to the user are the 1-based position in the list.
# ----------------------------------------------------------------------------

SA = [
    {"q": "Describe the seasonal process of stratification in a lake or pond. What are the layers of a stratified lake, and what drives and results from turnover?",
     "max": 10, "concepts": [
        ("Stratification forms as surface water warms and becomes less dense", 2,
         r"\bstratif\w*.*\b(?:warm|heat|summer|spring|temperat|density)|\b(?:warm|heat|summer|spring)\w*.*\bstratif",
         "Think about what seasonal change does to the temperature, and therefore the density, of surface water.",
         "In spring and summer the sun warms the surface, making it less dense. This warm layer stays separate from cooler, denser water below, forming distinct layers. That separation is stratification."),
        ("Epilimnion: warm, well-mixed upper layer", 1,
         r"\bepilimnion|\bupper (?:warm |well.mixed )?layer|\bsurface layer|\btop layer",
         "Name the layer at the top of the lake.",
         "The epilimnion is the upper, warm, well-mixed layer of a stratified lake. Wind and waves keep it mixed."),
        ("Metalimnion / thermocline: middle layer of rapid temperature change", 1,
         r"\bmetalimnion|\bthermocline",
         "Find the zone where temperature changes most rapidly with depth.",
         "The metalimnion is the middle layer. It contains the thermocline, the zone of rapid temperature change, usually from warmer water above to cooler water below."),
        ("Hypolimnion: cold, dense, stagnant bottom layer, low dissolved oxygen", 2,
         r"\bhypolimnion|\bbottom layer|\bdeep (?:cold )?layer|\bcold (?:dense )?(?:bottom|deep)",
         "Think about the coldest, deepest water in the lake and what happens to oxygen there.",
         "The hypolimnion is the lower layer. It is cool, relatively stagnant, and low in dissolved oxygen because it is cut off from the surface."),
        ("Turnover is driven by surface cooling (fall/winter) and/or wind", 2,
         r"\b(?:fall|autumn|cool|winter|wind|turbulen)",
         "What seasonal change makes the surface water cool and sink? What else can mix the water?",
         "In fall, surface water cools, becomes denser, and sinks. Wind also drives turbulent mixing. Both break down stratification."),
        ("Turnover mixes the water column and redistributes oxygen", 2,
         r"\bmix\w*|\boverturn\w*|\bturnover\w*",
         "Describe what happens to the layers when turnover occurs.",
         "Turnover mixes the whole water column from top to bottom. Oxygen from the surface is carried down, but turnover can also leave low dissolved oxygen throughout the water column."),
     ]},
    {"q": "Describe the predation cycle. What does it mean to be an optimal forager?",
     "max": 10, "concepts": [
        ("Stage: search", 1, r"\bsearch",
         "What is the first stage: how does a predator begin looking for food?",
         "Search is when a predator moves through its habitat looking for prey."),
        ("Stage: encounter", 1, r"\bencount",
         "After searching, what happens when predator and prey come into contact or near each other?",
         "An encounter occurs when predator and prey come into proximity."),
        ("Stage: detection", 1, r"\bdetect",
         "Before attacking, the predator must notice the prey. What is that stage called?",
         "Detection is when the predator perceives the prey, by sight, smell, or other senses."),
        ("Stage: attack", 1, r"\battack|\bambush|\bstrik|\blunge",
         "The predator commits to capturing the prey. What is this stage called?",
         "Attack is the pursuit or strike to capture prey. Ambush predators often launch a rapid surprise attack."),
        ("Stage: eating / digesting", 1, r"\beat|\bconsum|\bdigest|\bingest|\bswallow",
         "Two stages come after capture. What does the predator do with the prey?",
         "After the attack, the predator eats (consumes) the prey, then digests it."),
        ("Optimal forager maximizes net energy or benefit", 3,
         r"\boptimal forag|\bmaximi[sz]\w* .*(?:energy|benefit|return|gain)|\b(?:most|highest|greatest) .*(?:energy|benefit|return)|\bbenefit.*\bcost",
         "Consider what the forager is trying to gain from each feeding decision.",
         "Optimal foraging theory says animals adopt strategies that provide the most benefit, measured as energy gained, while searching for prey."),
        ("Optimal forager minimizes cost or predation risk", 2,
         r"\bminimi[sz]\w*|\bcost|\brisk|\bleast",
         "Benefits are only half the picture. What does the forager want to keep low?",
         "Costs include energy spent searching and pursuing prey, and the risk of being preyed upon. A good forager keeps these low relative to the net energy it gains."),
     ]},
    {"q": "What is the foraging arena, and what role does it play in fishes seeking prey?",
     "max": 10, "concepts": [
        ("A restricted volume or area", 2,
         r"\brestrict\w*|\bconfin\w*|\blimit\w* (?:area|volume|space|region)|\b(?:small|specific|defined) (?:area|volume|region|space)",
         "Think about the size of the space where feeding happens, compared with the whole habitat.",
         "The foraging arena is a restricted volume, not the whole habitat, where trophic interactions occur and vulnerable prey are found."),
        ("Where trophic interactions (predation/feeding) occur", 2,
         r"\binteract\w*|\btrophic|\bpredat\w*|\bfeed\w*",
         "What actually takes place inside this space?",
         "Within the arena, predators and prey interact through feeding."),
        ("Where vulnerable prey are found or concentrate", 3,
         r"\bvulnerable|\bconcentrat\w*|\b(?:found|gather\w*|aggregat\w*) .*prey|\bprey .*(?:found|concentrat|cluster|aggregat)",
         "Which prey are found here, and why would they be easier to catch?",
         "Vulnerable prey, such as those that are exposed or otherwise easy to catch, are found within the arena. This makes the arena productive for predators."),
        ("Predators search and encounter prey within it", 3,
         r"\bsearch|\bencount\w*|\bfind|\blocat\w*|\bfocus\w*|\bforag\w*|\bhunt\w*",
         "How does this area affect a predator's search for food?",
         "Because the arena concentrates vulnerable prey, a predator can focus its search there and find prey with less effort."),
     ]},
    {"q": "What does the term gape limitation mean, and how does it affect the feeding ecology of predators?",
     "max": 10, "concepts": [
        ("Upper limit to prey size is set by the predator's mouth opening", 3,
         r"\b(?:upper|maximum|largest|biggest) (?:limit|size|prey)|\blimit\w* .*(?:prey size|size of prey)",
         "What physical feature of the predator sets the largest prey it can handle?",
         "Gape limitation states that the largest prey a predator can eat is limited by the width of its open mouth, its gape."),
        ("Refers to mouth width (gape)", 2, r"\bmouth|\bgape",
         "Name the physical measurement of the predator's mouth that matters.",
         "Gape is the widest extent to which an organism can open its mouth."),
        ("Predators cannot eat prey wider than their gape", 3,
         r"\b(?:larger|bigger|too big|too large|greater)\b.*\b(?:eat|consum|swallow|ingest|prey)|\b(?:eat|consum|swallow|ingest)\w* .*(?:larger|bigger|too big|too large)",
         "What happens when prey is wider than the predator's mouth?",
         "A predator cannot swallow prey wider than its gape, so larger prey are out of reach."),
        ("Affects diet, prey size selection, or growth/ontogeny", 2,
         r"\bdiet|\bfeeding ecology|\bprey size|\bsize (?:selection|structure)|\bgrow\w*|\bontogen\w*",
         "Think about how this limit shapes what a predator eats over its life.",
         "Gape limits determine diet and prey size selection. As predators grow, their gape increases, so they can take larger prey."),
     ]},
    {"q": "What does it mean to be a crepuscular forager? What visual adaptations do crepuscular foragers have that make them effective at searching for diurnal or nocturnal prey?",
     "max": 10, "concepts": [
        ("Active during twilight (around dawn and dusk)", 3,
         r"\btwilight|\bdawn|\bdusk|\bcrepuscul\w*|\bhalf.hour",
         "When during the day are these foragers active?",
         "Crepuscular foragers are active mainly at twilight, roughly a half hour before or after dawn or dusk."),
        ("Visual adaptation for low light (rods, retinal summation, light sensitivity)", 4,
         r"\brods?\b|\bretin\w*|\bsummation|\blight.sensitiv\w*|\blow.light|\bdim light|\bnight vision|\blarge eyes?",
         "Think about what helps an eye see when light is dim. Which retinal cells do this?",
         "Rods are highly light-sensitive photoreceptors. Retinal summation, where several rods connect to one neuron, increases sensitivity in dim light."),
        ("Searches for diurnal or nocturnal prey", 3,
         r"\bdiurnal|\bnocturnal|\bnight|\bday",
         "Consider which prey are active at twilight, and why a twilight forager would benefit from seeing in low light.",
         "Twilight is when diurnal prey are fading and nocturnal prey are emerging, so crepuscular foragers can hunt both. Their low-light vision helps them see prey in those conditions."),
     ]},
    {"q": "What are ecosystem services, and what are the four main types?",
     "max": 10, "concepts": [
        ("Supporting services", 2.5, r"\bsupport\w*",
         "Think about the basic processes an ecosystem needs in order to function, such as nutrient cycling and habitat formation.",
         "Supporting services are the basic processes that keep ecosystems working, such as nutrient cycling, primary production, and habitat provision. They underpin the other services."),
        ("Provisioning services", 2.5, r"\bprovision\w*",
         "Think about the goods humans take from ecosystems.",
         "Provisioning services are the products people obtain from nature, such as food (including fish and seafood), fresh water, timber, fiber, and medicines."),
        ("Regulating services", 2.5, r"\bregulat\w*",
         "Think about natural processes that control conditions, such as climate, water quality, or disease.",
         "Regulating services are benefits from natural control of ecosystem processes. Examples include climate regulation, water purification, flood control, pollination, and disease control."),
        ("Cultural services", 2.5, r"\bcultur\w*",
         "Think about non-material benefits, such as recreation, spiritual value, or education.",
         "Cultural services are non-material benefits people get from ecosystems, including recreation, tourism, aesthetic enjoyment, spiritual meaning, and education."),
     ]},
    {"q": "Describe three types of concealment that fishes use to minimize their vulnerability within their foraging arenas.",
     "max": 10, "concepts": [
        ("Camouflage / crypsis: matching the background", 3.34,
         r"\bcamoufl\w*|\bcrypt\w*|\bblend\w*|\bmatch\w* .*(?:background|surround|environment|substrate|color)|\bbackground",
         "Think about how a fish's coloring compares with what is around it.",
         "Camouflage (crypsis) means matching the background, such as the color and pattern of the substrate or surroundings, so the fish is hard to see."),
        ("Countershading: dark back, light belly", 3.34,
         r"\bcountershad\w*|\blight\w* (?:belly|underside|ventral)|\bpale (?:belly|underside|ventral)|\bdark\w* (?:back|dorsal)",
         "Consider how light falls on a fish from above, and how its coloring can offset that.",
         "Countershading means a dark back and a light belly. Light from above makes the fish look flat and less visible against the background."),
        ("Disruptive coloration: stripes, blotches, or patterns that break up outline", 3.34,
         r"\bdisruptive|\bstripe\w*|\bblotch\w*|\bpattern\w*",
         "Think about patterns that break up the fish's outline.",
         "Disruptive coloration uses stripes, blotches, or contrasting patterns that break up the body outline, so the fish is harder to recognize."),
        ("Hiding in substrate or cover (burying, sheltering, crevices, vegetation)", 3.34,
         r"\bhid\w*|\bbur\w*|\bshelter\w*|\bcover\w*|\bconceal\w*|\bcrevice\w*|\bsubstrate|\bsand\b|\bvegetation",
         "Think about where fish go to avoid being seen.",
         "Fish reduce detection by burying in sand or mud, sheltering in vegetation, or hiding in crevices and other cover."),
     ]},
    {"q": "What is aggressive mimicry, and what is an example of this strategy among fishes?",
     "max": 10, "concepts": [
        ("Predator resembles another object or organism", 3,
         r"\bresembl\w*|\bmimic\w*|\blook\w* like|\bdisguis\w*|\bimitat\w*|\bappear\w* (?:as|like)",
         "What does the predator look like, and what does it pretend to be?",
         "In aggressive mimicry, the predator resembles another object or organism, so prey do not see it as a threat."),
        ("Lures prey close to the predator", 3,
         r"\blure\w*|\battract\w*|\bentice\w*|\bclose enough|\bapproach\w*|\bdraw\w* .*(?:close|prey)",
         "What does the predator do to bring prey near?",
         "The disguise lets the predator lure or attract prey close enough to strike."),
        ("Ambush or surprise attack once prey is close", 2,
         r"\bambush\w*|\bsurpris\w*|\bstrik\w*|\battack\w*|\bcatch\w*",
         "What happens once prey is close enough?",
         "Once prey is close, the predator uses a sudden ambush or surprise attack to capture it."),
        ("Fish example (e.g., anglerfish, sabertooth blenny)", 2,
         r"\bangler\w*|\bfrogfish\w*|\bsabre|\bsaber|\bblenny|\bplagiotremus|\bcleaner (?:wrasse|fish|goby|shrimp)",
         "Think of a fish with a lure, or one that imitates a cleaner fish.",
         "Examples include the anglerfish, whose lure resembles prey, and the sabertooth blenny, which mimics cleaner wrasse to approach and bite its prey."),
     ]},
    {"q": "Describe and contrast schooling versus shoaling behavior among fishes.",
     "max": 10, "concepts": [
        ("Schooling: fish group together", 1, r"\bschool\w*",
         "Describe the arrangement when fish are tightly coordinated.",
         "Schooling fish group together and move as one. The term describes a tight, coordinated group."),
        ("Schooling: typically a single species", 1.5, r"\b(?:same|one|single) species",
         "Think about the species makeup of a school.",
         "Schools typically consist of only one species."),
        ("Schooling: fish cue off one another and swim in unison", 2,
         r"\bunison|\bsynchron\w*|\bcue\w*|\bmimic\w* (?:each other|one another)",
         "How do schooling fish coordinate their movement?",
         "Fish in a school cue off one another and swim in unison, so the group moves in synchrony."),
        ("Shoaling: fish group together", 1, r"\bshoal\w*",
         "A shoal is also a group. What is the difference?",
         "Shoaling fish also group together, but the grouping is looser."),
        ("Shoaling: often more than one species", 1.5,
         r"\b(?:more than one|multiple|several|different|mixed|two|many) species|\bmixed.species",
         "Think about what shoals can contain that schools typically do not.",
         "Shoals often consist of more than one species."),
        ("Shoaling: fish do not cue off one another or swim in unison", 3,
         r"\bnot (?:cue|swim|sync|coordinat|in unison)|\bwithout (?:cue|sync|coordinat|unison)|\bdo not (?:cue|swim)|\bless (?:coordinat|synchron)",
         "Compare how coordinated shoaling fish are with schooling fish.",
         "Shoaling fish do not cue off one another or swim in unison. This is the key contrast with schooling."),
     ]},
    {"q": "What is a community, and what are major factors that affect community dynamics?",
     "max": 10, "concepts": [
        ("Community = populations of two or more species in a habitat or area", 3,
         r"\b(?:two|2|multiple|several|more than one) (?:or more )?(?:species|populations)|\bpopulations? of .*species|\bgroup of populations",
         "Think about how many species, and how many populations, a community must contain.",
         "A community is a group of populations of two or more species that live together in a given habitat or geographical area."),
        ("Competition", 2, r"\bcompet\w*",
         "What negative interaction occurs when species need the same resource?",
         "Competition is a negative interaction between species that use the same limited resource in a community or ecosystem."),
        ("Predation / prey interactions", 2, r"\bpredat\w*|\bprey",
         "Which interaction links consumers and the organisms they eat?",
         "Predator-prey interactions shape community structure by controlling prey populations."),
        ("Disturbance", 1.5, r"\bdisturb\w*",
         "What kind of temporary event changes conditions in an ecosystem?",
         "A disturbance is a temporary change in environmental conditions, such as a storm or flood, that causes a pronounced change in an ecosystem."),
        ("Succession", 1.5, r"\bsuccess\w*",
         "What happens to species composition over time?",
         "Succession is the process by which species composition and relative abundance in a community shift over time."),
     ]},
    {"q": "What is a trophic cascade? Describe an example with fishes observed in a freshwater and a marine ecosystem.",
     "max": 10, "concepts": [
        ("Removal or loss of top predators", 2,
         r"\bremov\w*|\bloss\b|\beliminat\w*|\boverfish\w*|\bdeplet\w*|\bdeclin\w* .*predator",
         "What starts the cascade? Think about which organisms are taken out.",
         "A trophic cascade begins with the removal of top-level predators, often through overfishing or other losses."),
        ("Indirect interactions", 2, r"\bindirect\w*",
         "The effect reaches lower levels without direct contact. What kind of interaction is this?",
         "Trophic cascades are indirect interactions. Removing the top predator changes the abundance of prey, which changes the species below them."),
        ("Altered predator-prey interactions", 2, r"\bprey|\bpredator\w*",
         "Which relationships change once the top predator is gone?",
         "With predators removed, prey populations can change in ways that alter predator-prey relationships down the food chain."),
        ("Dramatic changes in ecosystem structure or function", 2,
         r"\bstructur\w*|\bfunction\w*|\bdramatic\w*|\becosystem\w*",
         "What might change about the overall ecosystem?",
         "These changes can dramatically alter ecosystem structure and functioning, such as the loss or growth of particular habitat-forming species."),
        ("Freshwater example", 1,
         r"\bfreshwater|\blake\w*|\briver\w*|\bstream\w*|\bpond\w*|\byellowstone|\bwolf|\bwolves|\bpike|\bbass|\btrout",
         "Think of a lake, river, or stream example.",
         "In lakes, removing piscivorous (predatory) fish can let planktivorous fish increase. Their grazing of zooplankton then increases algae."),
        ("Marine example", 1,
         r"\bmarine|\bocean\w*|\bsea\b|\bcod\b|\botter\w*|\burchin\w*|\bkelp|\bcoral\w*|\bgulf\b|\bshark\w*",
         "Think of kelp forests or other ocean ecosystems.",
         "In a marine example, the loss of sea otters allowed sea urchin populations to expand, and the urchins grazed down kelp forests."),
     ]},
    {"q": "What is a regime shift, and what were the major changes in the fish community of the northwest Atlantic regime shift since the 1960s?",
     "max": 10, "concepts": [
        ("Definition: large, abrupt, persistent change maintained by feedbacks", 3,
         r"\babrupt\w*|\blarge.scale|\bpersist\w*|\bfeedback\w*|\breinforc\w*",
         "What are the features of a regime shift: how big, how fast, and what keeps it going?",
         "A regime shift is a large-scale, often abrupt change in ecosystem structure and function that persists because of reinforcing processes or feedbacks."),
        ("Decline of groundfish (e.g., cod, haddock, flatfish)", 3.5,
         r"\bcod\b|\bgroundfish|\bflatfish|\bhaddock|\bdemersal",
         "Which large bottom-dwelling fishes were dominant in the northwest Atlantic before the 1960s?",
         "Groundfish such as cod and haddock declined sharply in the northwest Atlantic after the 1960s, largely due to heavy fishing pressure."),
        ("Increase in invertebrates or small pelagic fishes", 3.5,
         r"\binvertebrate\w*|\bpelagic\w*|\bshrimp|\bcrustacean\w*|\blobster|\bjellyfish",
         "What became more common as the groundfish declined? Think about shrimp, crustaceans, or small schooling fishes.",
         "Invertebrates such as shrimp, crustaceans, and jellyfish, along with small pelagic fishes, became more abundant as the groundfish declined."),
     ]},
    {"q": "Why are population growth and surplus production maximal at approximately 1/2 BMAX?",
     "max": 10, "concepts": [
        ("Growth is greatest at half of carrying capacity (midpoint)", 4,
         r"\bhalf|\b1/2|\b50%|\bmidpoint|\bmiddle|\bone.half",
         "What fraction of carrying capacity is the population at when it grows fastest?",
         "In the Schaefer logistic model, the population grows fastest at half of its maximum biomass (carrying capacity), 1/2 BMAX."),
        ("Surplus production / growth rate peaks at that point", 3,
         r"\bsurplus\w*|\bgrowth rate|\bmaximum growth|\bfastest|\bmax\w* (?:growth|production)",
         "Where is surplus production greatest on a logistic growth curve?",
         "Surplus production is the growth above what is needed to replace the individuals removed or lost. It peaks at 1/2 BMAX, which is why MSY occurs there."),
        ("Density-dependence: fewer limits on reproduction and recruitment at intermediate density", 3,
         r"\bdensity|\bcompensat\w*|\breproduc\w*|\brecruit\w*|\bbirth\w*|\bcrowd\w*|\bresource\w*",
         "What changes in a population as its density falls from the maximum?",
         "At intermediate density there is more room and more resources per individual, so reproduction and recruitment are high. Near carrying capacity, density-dependent limits reduce them."),
     ]},
    {"q": "What is the concept of MSY, and why is it considered a fallacy?",
     "max": 10, "concepts": [
        ("MSY is theoretical, based on model assumptions or constant conditions", 3,
         r"\btheoretic\w*|\bhypothetic\w*|\bequilibri\w*|\bconstant\w*|\bstatic\b|\bassum\w*|\bmodel\w*",
         "Consider what assumptions the MSY calculation makes about the population and its environment.",
         "MSY is a theoretical value derived from models that assume a stable, equilibrium population under constant conditions. Real populations rarely meet those assumptions."),
        ("Ignores environmental variability and uncertainty", 3,
         r"\bvariab\w*|\bfluctuat\w*|\benvironment\w*|\bclimate|\bchanging|\buncertain\w*|\bstochastic",
         "What real-world factors change over time and would alter a population's growth?",
         "Environmental variability, such as climate change or natural fluctuation, changes productivity from year to year, so a fixed MSY can be unreliable."),
        ("Ignores ecosystem / species interactions and age or size structure", 2,
         r"\becosystem\w*|\binteract\w*|\bpredat\w*|\bfood web|\bage\b|\bsize structure|\bmultispecies",
         "Think about what MSY ignores about other species and about the age makeup of the population.",
         "MSY is usually calculated for a single species. It ignores predator-prey and other ecosystem interactions, as well as the age and size structure of the population."),
        ("Can lead to overfishing or stock collapse", 2,
         r"\boverfish\w*|\bcollaps\w*|\boverestimat\w*|\bdeplet\w*|\bunsustainab\w*|\boverharvest\w*",
         "What is the risk if a fishery targets MSY and the estimate is wrong?",
         "If the estimate is too high, or conditions change, fishing at MSY can drive a stock below its sustainable level, causing overfishing and possibly collapse."),
     ]},
    {"q": "What are advantages of managing a fishery toward a target that is OY versus a threshold that is MSY?",
     "max": 10, "concepts": [
        ("Accounts for economic, social, or cultural factors", 3,
         r"\beconom\w*|\bsocial\w*|\bcultur\w*|\bcommunit\w*",
         "Think about what goals beyond biology a fishery may serve.",
         "Optimum yield accounts for economic, social, and cultural factors, such as the value of fishing to communities, in addition to the biology of the stock."),
        ("Accounts for ecological factors", 2, r"\becolog\w*|\becosystem\w*|\bhabitat\w*|\bpredator\w*|\bprey\b",
         "Think about the broader system the fish live in.",
         "OY considers ecological factors, such as the role of the species in its ecosystem and its predators and prey."),
        ("Builds in a buffer for uncertainty or a safety margin", 3,
         r"\buncertain\w*|\bbuffer\w*|\bmargin of safety|\bsafety margin|\bprecaution\w*|\bvariab\w*",
         "How do managers deal with the fact that population estimates are imperfect?",
         "OY sets the target below the maximum and builds in a margin of safety. This buffers against uncertainty in stock estimates and environmental variation."),
        ("Lower risk of overfishing (target set below the threshold)", 2,
         r"\boverfish\w*|\brisk\w*|\bbelow\b|\blower\b|\bconservative\w*|\bsafer\b",
         "What is the practical effect of a target that sits below the threshold?",
         "Because OY is typically set below MSY, managing toward it lowers the risk of overfishing and gives the stock room to recover."),
     ]},
    {"q": "What is the concept of fishing down the food web, and what are its implications for the sustainability of fisheries?",
     "max": 10, "concepts": [
        ("Large or top predators are removed first", 2.5,
         r"\btop\b|\blarge\w*|\bbig\w*|\bpredator\w*|\bapex\b",
         "Which fishes are usually removed first?",
         "Fisheries first target large, high trophic level predators, such as tunas and groupers, because they are valuable."),
        ("Fisheries shift to smaller, lower trophic level species", 3,
         r"\bsmaller\b|\bsmall\w*|\blower trophic|\blower.level|\blower on the food web|\blow(?:er)? (?:trophic|food)",
         "As the big fish decline, what do fishers catch instead?",
         "As top predators decline, fisheries move to smaller, lower trophic level species, which are usually less valuable per individual."),
        ("Happens progressively over time", 1.5,
         r"\bover time|\bprogressive\w*|\bsequential\w*|\bsuccessive\w*|\bsequence\w*|\bgradual\w*",
         "Is this a single event or a sequence?",
         "Fishing down the food web is a gradual process over time, with each step moving to lower trophic levels."),
        ("Implication: reduced sustainability, instability, or lower value", 3,
         r"\bunsustainab\w*|\bcollaps\w*|\binstab\w*|\bdeplet\w*|\blower value|\bless valuable|\becosystem\w*",
         "What happens to the ecosystem and the fishery when the catch becomes smaller and less valuable?",
         "This pattern can destabilize ecosystems and reduce fishery value and sustainability, because the catch is made of smaller species and the community loses its top predators."),
     ]},
    {"q": "Describe the federal fishery management council system in the US. Who serves on the councils, and what power do they have to manage or regulate federal fisheries?",
     "max": 10, "concepts": [
        ("Eight regional councils", 2, r"\beight\b|\b8 councils",
         "How many federal councils were set up?",
         "There are eight federal fishery management councils in the US."),
        ("Established by the Magnuson-Stevens Act (1976)", 2, r"\bmagnuson|\b1976",
         "Which 1970s law created them?",
         "The Magnuson-Stevens Fishery Conservation and Management Act of 1976 established the councils."),
        ("Members: state marine fishery managers and governor-appointed constituents", 3,
         r"\bgovernor\w*|\bappoint\w*|\bconstituent\w*|\bstate\w* .*(?:manag|fisher|agenc)",
         "Who serves on the councils?",
         "Councils are composed of state marine fishery managers and constituents appointed by governors."),
        ("Power: set regulations for federal waters (within the EEZ)", 3,
         r"\bregulat\w*|\bfederal waters|\b200.mile|\beez\b|\bset\w* (?:rules|regulations|quota)",
         "What do the councils do with the waters under federal jurisdiction?",
         "Councils set fishery regulations for US federal waters, which extend from state waters out to 200 miles from the coast (the EEZ)."),
     ]},
    {"q": "What are examples of both traditional and non-traditional fisheries management measures employed in the US?",
     "max": 10, "concepts": [
        ("Traditional: seasons, size or bag limits, gear restrictions", 4,
         r"\bsize limit|\bbag limit|\bbag\b|\bclosed season|\bseason\w*|\bgear\b|\bcatch limit|\btotal allowable|\btac\b",
         "Think about measures that limit when, how big, or how fish are caught.",
         "Traditional measures include closed seasons, minimum size and bag limits, and gear restrictions."),
        ("Non-traditional: marine protected areas (no-take zones)", 3,
         r"\bmarine protected|\bmpa\b|\bno.take\b",
         "Think about areas where no fishing is allowed.",
         "A marine protected area is a no-take zone set aside to protect biodiversity, spawning stock, or population structure."),
        ("Non-traditional: individual transferable quotas (ITQs)", 3,
         r"\bindividual transfer\w*|\bitq\b|\bcatch shares?\b|\btransferable quota",
         "Think about a system where access to the fish is owned by individual fishermen.",
         "Individual transferable quotas give fishermen ownership of shares of the catch limit, which they can trade, sell, or lease."),
     ]},
    {"q": "What harm can be caused to fish populations and ecosystems when governments subsidize fishing fleets that cannot harvest enough fish to break even?",
     "max": 10, "concepts": [
        ("Encourages overcapacity and overfishing", 4,
         r"\boverfish\w*|\bovercapacit\w*|\bexcess\w* (?:capacity|vessels|boats)|\btoo many (?:boats|vessels)",
         "Consider what subsidies do to the number of boats chasing the fish.",
         "Subsidies keep unprofitable vessels fishing, which creates overcapacity: more fishing capacity than the fish can sustain."),
        ("Depletes stocks or drives declines and collapse", 3,
         r"\bdeplet\w*|\bcollaps\w*|\bdeclin\w*|\bunsustainab\w*",
         "What happens to fish populations when fishing pressure stays high?",
         "Continued fishing pressure from subsidized fleets depletes stocks and can drive them toward collapse."),
        ("Damages habitats and ecosystems (bycatch, habitat, biodiversity)", 3,
         r"\becosystem\w*|\bhabitat\w*|\bbycatch|\becolog\w*|\bbiodivers\w*",
         "Think about effects beyond the target species.",
         "Overfishing and unselective gear can harm habitats and cause bycatch, damaging ecosystems and biodiversity."),
     ]},
    {"q": "What is an invasive species, and what steps must an introduced species proceed through before it is considered invasive?",
     "max": 10, "concepts": [
        ("Introduction into a region where it did not previously exist", 2.5,
         r"\bintroduc\w*|\breleas\w*|\barriv\w*|\btransport\w*",
         "How does a species first get into a new region?",
         "A species must first be introduced, by human transport or release, into a region where it did not previously occur."),
        ("Establishment (self-sustaining population)", 2.5,
         r"\bestablish\w*|\bpersist\w*|\bself.sustain\w*",
         "What must the population achieve in the new region to survive?",
         "Establishment means the introduced population survives and reproduces, forming a self-sustaining population."),
        ("Spread across the region", 2.5, r"\bspread\w*|\bexpand\w*|\bdispers\w*|\bcolonize\w*",
         "What happens after the population is established?",
         "Spread means the population expands its range beyond the original introduction site."),
        ("Causes ecological harm", 2.5,
         r"\bharm\w*|\bdamag\w*|\bimpact\w*|\bnegative\w*|\bdisplac\w*|\bcompet\w*|\bdecline\w*",
         "What must the species do to be classed as invasive, beyond surviving?",
         "A species is invasive only if it causes ecological harm, such as competing with, preying on, or displacing native species."),
     ]},
    {"q": "Contrast in relative terms the financial costs of conservation versus restoration.",
     "max": 10, "concepts": [
        ("Conservation or prevention is far cheaper", 3.5,
         r"\bprevent\w*|\bconserv\w*|\bpreserv\w*|\bearly\b",
         "Which approach avoids damage before it happens?",
         "Conservation and prevention, which protect resources before they are degraded, are far less costly than restoration."),
        ("Restoration is the more expensive option", 3, r"\brestor\w*",
         "What is needed to return degraded habitat to its natural condition?",
         "Restoration returns degraded habitats or resources to their natural condition, and it is typically much more expensive."),
        ("Gives a relative comparison (much cheaper, orders of magnitude, many times more)", 3.5,
         r"\bcheap\w*|\bless expens\w*|\bmore expens\w*|\bexpens\w* .*(?:restor|more|much)|\borders? of magnitude|\bmuch (?:more|higher|greater)|\bmany times|\bfar more|\bcost\w* .*(?:more|less|much)",
         "Try to express the difference as a multiple, such as how many times more one costs than the other.",
         "Restoration often costs many times more than conservation, which is why prevention is usually the cost-effective choice."),
     ]},
    {"q": "Describe four factors that enhance the likelihood of success for invasive species.",
     "max": 10, "concepts": [
        ("Generalist diet or broad habitat tolerance", 2.5,
         r"\bgeneralist\w*|\bbroad diet|\bdiet breadth|\bomnivor\w*|\bvaried diet|\bwide range of (?:food|prey|habitat)",
         "What kind of diet or habitat range helps an introduced species survive in unfamiliar places?",
         "Generalists can feed on a wide variety of food and tolerate varied habitats, so they can exploit new environments."),
        ("High propagule pressure (many or repeated introductions)", 2.5,
         r"\bpropagule\w*|\bmany introduc\w*|\brepeated introduc\w*|\bhigh numbers? of|\bnumber of (?:individuals|introduc\w*)",
         "How do the number and frequency of introductions matter?",
         "Propagule pressure is the number of individuals introduced and how often introductions occur. More introductions raise the chance that a species establishes."),
        ("High reproductive rate or fast growth", 2.5,
         r"\breproduc\w*|\bfecund\w*|\bbreed\w*|\bgrowth rate|\bfast.growing",
         "Which biological trait lets a population rebound quickly?",
         "High reproductive rates and fast growth let a population establish and spread quickly."),
        ("Few natural enemies or predators (enemy release, co-evolution)", 2.5,
         r"\bpredator\w*|\benem\w*|\bparasit\w*|\bco.evol\w*|\bnatural control|\bno natural\b|\bnaive\w*",
         "Think about what the species leaves behind in its native range.",
         "Invaders often leave their natural predators and parasites behind, which is enemy release. Native species have not co-evolved with the newcomer, so they lack defenses against it."),
     ]},
    {"q": "Describe the characteristics of invasive lionfish that made them the most effective marine fish invasive species on the planet, and their introduction history in the Western Atlantic.",
     "max": 10, "concepts": [
        ("Generalist, voracious predator", 2,
         r"\bvoracious\w*|\bgeneralist\w*|\bpredat\w*|\bdiverse diet|\beat\w* (?:almost )?(?:anything|many)",
         "What does the lionfish eat, and how much?",
         "Lionfish are voracious generalist predators that eat many small reef fishes and invertebrates."),
        ("High reproduction", 2, r"\breproduc\w*|\bspawn\w*|\bfecund\w*|\bbreed\w*",
         "Consider how quickly lionfish populations can grow.",
         "Lionfish reproduce frequently and in large numbers, producing many offspring per year."),
        ("Few natural predators in the invaded range", 2,
         r"\bfew (?:natural )?predators|\bno natural|\black\w* (?:of )?(?:natural )?predators|\bnatural predators",
         "What keeps lionfish populations in check in their native range but not in the Atlantic?",
         "In the invaded Atlantic, lionfish have few natural predators to limit their numbers."),
        ("Venomous spines for defense", 2, r"\bvenom\w*|\bspin\w*|\bdefen\w*",
         "How does the lionfish defend itself?",
         "Lionfish have venomous dorsal spines that deter predators and make them hard for other fishes to handle."),
        ("Introduced via aquarium release off Florida in the late 1980s, then spread", 2,
         r"\bflorida\b|\baquarium|\blate 1980|\b1980s?\b|\bcaribbean|\bgulf\b",
         "Where and when did the invasion begin?",
         "Lionfish were introduced off Florida's east coast in the late 1980s through aquarium releases. They then spread throughout the western Atlantic, the Caribbean, and the Gulf of Mexico."),
     ]},
    {"q": "Describe examples of direct and indirect effects of invasive lionfish on marine fishes in Florida.",
     "max": 10, "concepts": [
        ("Direct: predation on small or juvenile reef fishes", 4,
         r"\beat\w*|\bconsum\w*|\bpredat\w*|\bprey\w*|\bjuvenile\w*|\brecruit\w*",
         "What do lionfish directly consume on reefs?",
         "Lionfish directly prey on small and juvenile native reef fishes, reducing their numbers."),
        ("Indirect: competition with native predators for shared prey", 3,
         r"\bcompet\w*|\bindirect\w*|\bcascad\w*|\bprey (?:populations|abundance) (?:declin|decreas|reduc)|\breduc\w* .*(?:prey|recruit)",
         "What do lionfish share with native predators, and how might that affect native populations?",
         "Lionfish compete with native predators, such as groupers and snappers, for shared prey. This can lower prey abundance and ripple through the food web."),
        ("Names affected native reef fishes", 3,
         r"\bgrouper\w*|\bsnapper\w*|\bwrasse\w*|\bdamsel\w*|\bgoby\w*|\bcleaner\w*|\bbass\b|\bhamlet\w*|\bblenn\w*|\bparrotfish\w*",
         "Think of common Florida reef fishes.",
         "Affected native species include groupers, snappers, wrasses, damselfish, gobies, and cleaner fishes, many of which are important reef species."),
     ]},
]

LA = [
    {"q": "What are the parameters of the Schaefer logistic growth model? What does the general shape of the function imply about the trajectory of population growth?",
     "max": 20, "concepts": [
        ("Intrinsic growth rate (r)", 4, r"\br\b|\bintrinsic|\bgrowth rate",
         "What term describes the potential growth rate of the population when density is low?",
         "r is the intrinsic growth rate, the maximum per capita growth rate when density is low."),
        ("Carrying capacity (K or BMAX), the maximum biomass the environment supports", 4,
         r"\bcarrying capacity|\bk\b|\bbmax|\bmaximum (?:biomass|population)|\bmax\w* biomass",
         "What limits the maximum size the population can reach?",
         "K, or BMAX, is the carrying capacity: the maximum biomass the environment can support."),
        ("Current biomass (B) as the state variable", 2, r"\bbiomass|\bpopulation size|\bb\b",
         "What variable describes the current size of the population?",
         "B is the current biomass, the state variable whose change over time the model describes."),
        ("Shape: S-shaped or logistic; growth accelerates, then slows toward K", 6,
         r"\bsigmoid|\bs.shaped|\blogistic|\bs curve|\bplateau|\bparabol\w*|\binverted u|\bslow\w* .*(?:carrying|capacity|maximum|approach)|\bapproach\w* .*(?:carrying|capacity|maximum|equilibri)",
         "Describe the path the population takes from low biomass to carrying capacity.",
         "The model gives a sigmoid (S-shaped) logistic curve. Growth accelerates as the population rises, slows as it approaches K, and levels off at carrying capacity."),
        ("Growth and surplus production peak at half of BMAX", 4,
         r"\bhalf|\b1/2|\b50%|\bmidpoint",
         "At what fraction of K does growth peak?",
         "Growth and surplus production peak at 1/2 BMAX, which is the basis for MSY."),
     ]},
    {"q": "What role has globalization played in the spread of introduced species around the planet? What effect has global trade had on the vulnerability of nations to invasive species?",
     "max": 20, "concepts": [
        ("Trade and shipping carry species past natural barriers (ballast water, aquarium or aquaculture trade)", 5,
         r"\btrad\w*|\bshipping\b|\bballast|\bship\w*|\baquarium|\bpet trade|\bcargo\b|\btransport\w*|\bimport\w*",
         "What human activities move species across oceans?",
         "Global trade and shipping, including ballast water and the aquarium and aquaculture trade, carry species past natural dispersal barriers."),
        ("Increases the number and frequency of introductions (propagule pressure)", 5,
         r"\bpropagule\w*|\bintroduc\w*|\bnumber of|\bfrequen\w* of|\bincreas\w* .*(?:introduc|species|arriv)",
         "How does increased trade change how often species arrive in new places?",
         "Globalization increases propagule pressure, meaning the number and frequency of introductions, which raises the chance that a species establishes."),
        ("Makes nations more vulnerable or exposed to new invaders", 5,
         r"\bvulnerab\w*|\bexpos\w*|\bmore at risk|\bthreat\w*|\bsusceptib\w*",
         "How does trade change a nation's exposure to new species?",
         "Nations with high trade volume face more invasion pathways, which makes them more vulnerable to new invaders."),
        ("Consequences: establishment where natural controls are absent; agriculture or ecological damage", 5,
         r"\bagricult\w*|\bcrop\w*|\bnatural (?:control|enem|predator)|\bno natural|\bdamag\w*|\bcost\w*|\bnaive\w*|\bnew (?:region|habitat|environment|area)",
         "What happens to species that establish in regions where their natural controls are absent?",
         "Introduced species that establish where their natural predators and competitors are absent can cause agricultural losses and ecological damage."),
     ]},
    {"q": "Describe direct versus indirect effects of increased atmospheric CO2 concentrations and global climate change on fish and fish communities.",
     "max": 20, "concepts": [
        ("Direct: physiological effects of warming, acidification, or lower oxygen", 5,
         r"\bphysiolog\w*|\bmetabol\w*|\bthermal\b|\btemperatur\w*|\bwarm\w*|\bacidif\w*|\bhypox\w*|\boxygen\b|\bsurviv\w*|\bgrowth\b",
         "What direct physical effects do warmer, more acidic, or less oxygenated waters have on fish bodies?",
         "Warming changes metabolic rate and thermal tolerance, acidification alters physiology, and lower oxygen limits survival and growth."),
        ("Direct: sensory or behavioral changes (smell, hearing, navigation)", 3,
         r"\bsensor\w*|\bsens\w*|\bbehavio\w*|\bolfact\w*|\bhearing\b|\bnavigat\w*|\bsmell\w*",
         "Think about the senses fish use to find food and avoid predators.",
         "Acidification can impair fish smell, hearing, and behavior, which affects predator avoidance and navigation."),
        ("Indirect: changes to prey, habitat, or food web (e.g., coral or seagrass loss)", 5,
         r"\bindirect\w*|\bprey\b|\bfood web\b|\bhabitat\w*|\bcoral\w*|\bseagrass\w*|\bkelp\b|\bfood\b",
         "Think about effects that reach fish through other organisms or the places they depend on.",
         "Indirect effects include losses of coral reefs and seagrass habitat, and changes in prey availability, which alter the food web fish depend on."),
        ("Shifts in distribution, range, or migration (e.g., poleward)", 4,
         r"\bdistribut\w*|\brange shift|\bpoleward|\bmigrat\w*|\bshift\w* (?:range|distribution|north)|\bphenolog\w*",
         "Think about where fish live and how that might change.",
         "Warming drives species to shift their ranges, often poleward, and can change migration patterns and seasonal timing."),
        ("Altered species interactions and community structure", 3,
         r"\bcommunit\w*|\binteract\w*|\bcompet\w*|\bpredat\w*|\bstructure\w*",
         "Think about how communities change when some species arrive and others leave.",
         "Shifting ranges change which species coexist, altering competition and predation and reshaping fish communities."),
     ]},
    {"q": "What drives seasonal stratification in marine ecosystems? What is a pycnocline, and what typically happens to dissolved oxygen below the pycnocline in summer? How is this resolved?",
     "max": 20, "concepts": [
        ("Seasonal warming of surface water drives stratification", 4,
         r"\bseason\w*|\bwarm\w*|\bsummer\b|\bheat\w*|\bsolar\b|\btemperatur\w*",
         "What seasonal change in the surface water sets up stratification?",
         "In spring and summer, solar heating warms surface water, creating a lighter layer above denser water."),
        ("Pycnocline: layer where density increases rapidly with depth", 4,
         r"\bpycnocline|\bdensity .*(?:increas|rapid|depth)|\brapid\w* .*density|\brapid\w* (?:change|increase)",
         "Name the layer where density changes sharply with depth.",
         "The pycnocline is a layer in the water column where density increases rapidly with depth."),
        ("Density gradient driven by salinity and temperature", 4,
         r"\bsalin\w*|\bdensity .*(?:temperatur|salin)|\b(?:temperatur|salin)\w* .*density",
         "Density depends on more than temperature. What else affects it?",
         "Density depends on both temperature and salinity, and the pycnocline is principally driven by gradients in these two."),
        ("Oxygen declines or becomes low (hypoxia) below the pycnocline", 4,
         r"\bhypox\w*|\banox\w*|\boxygen\b.*\b(?:low|declin|deplet|reduc|less)|\b(?:low|declin|deplet|reduc)\w* .*oxygen",
         "What happens to dissolved oxygen beneath a density barrier?",
         "Below the pycnocline, mixing is blocked, so oxygen is not replenished from the surface and can become depleted (hypoxic)."),
        ("Resolved by mixing: fall cooling, wind, or turnover breaks stratification", 4,
         r"\bmix\w*|\bturnover\w*|\boverturn\w*|\bcool\w*|\bwind\w*|\bfall\b|\bautumn|\bbreak\w* down|\bbreakdown",
         "What seasonal change weakens the density barrier?",
         "In fall, surface cooling and wind mix the water column, breaking down stratification and redistributing oxygen. This is called overturn."),
     ]},
]

# ----------------------------------------------------------------------------
# Definitions
# ----------------------------------------------------------------------------

STOP = set("""a an the and or of to in on for with by from as at is are was were be been
being that this these those it its into than then their there they them which who whom
whose what when where why how such can may also each other both not no per via over
under between among about during through while within without only more most less many
much very some any all one two does do""".split())


def stem(w):
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def words(text):
    return re.findall(r"[a-z]+", text.lower())


def load_definitions():
    defs, seen = [], set()
    if not os.path.exists(FLASHCARDS):
        return defs
    with open(FLASHCARDS, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 2:
                continue
            term = re.sub(r"\s*\(Week \w+\)", "", row[0]).strip()
            if term.lower() in seen:  # drop repeated terms across weeks
                continue
            seen.add(term.lower())
            term_stems = {stem(w) for w in words(term)}
            keys = {}
            for w in words(row[1]):
                if len(w) < 4 or w in STOP:
                    continue
                s = stem(w)
                if s in term_stems or s in keys:
                    continue
                keys[s] = w
            defs.append({"term": term, "back": row[1], "keys": keys})
    return defs


class Pool:
    """Cycles through items in random order, reshuffling when exhausted."""

    def __init__(self, items):
        self.items = list(items)
        self.left = []

    def next(self):
        if not self.left:
            self.left = self.items[:]
            random.shuffle(self.left)
        return self.left.pop()


# ----------------------------------------------------------------------------
# Grading
# ----------------------------------------------------------------------------

def grade_definition(q, answer):
    ans_stems = {stem(w) for w in words(answer)}
    hit = [orig for s, orig in q["keys"].items() if s in ans_stems]
    miss = [orig for s, orig in q["keys"].items() if s not in ans_stems]
    need = max(1, math.ceil(0.6 * len(q["keys"])))
    score = min(DEF_MAX, DEF_MAX * len(hit) / need)
    return score, hit, miss


def grade_rubric(q, answer):
    """Returns (score, earned, missed); each entry is (number, label, points)."""
    text = " ".join(answer.lower().split())
    earned, missed, total = [], [], 0.0
    for num, (label, pts, pat, _hint, _more) in enumerate(q["concepts"], start=1):
        if re.search(pat, text):
            earned.append((num, label, pts))
            total += pts
        else:
            missed.append((num, label, pts))
    return min(total, q["max"]), earned, missed


def verdict(score, mx):
    pct = score / mx
    if pct >= 0.9:
        return "FULL CREDIT"
    if pct >= 0.5:
        return "PARTIAL CREDIT"
    return "INSUFFICIENT"


# ----------------------------------------------------------------------------
# Display and session
# ----------------------------------------------------------------------------

KIND_LABEL = {"sa": "SHORT ANSWER", "def": "DEFINITION", "la": "LONG ANSWER"}
RESULTS_HEADER = ["timestamp", "type", "question", "score", "max", "verdict"]


def show_hints(q, only=None):
    """Prints hints for all rubric points, or only point `only`."""
    concepts = q["concepts"]
    if only is not None:
        if not 1 <= only <= len(concepts):
            print(f"There is no point {only} in this question (1 to {len(concepts)}).")
            return
        print(f"Hint for point {only}: {concepts[only - 1][3]}")
        return
    print("Hints (these point you toward the answer without giving it):")
    for num, concept in enumerate(concepts, start=1):
        print(f"  ({num}) {concept[3]}")


def show_more(q, kind, number):
    if kind == "def":
        print("Explanations are for short and long answer questions. The reference definition is shown after grading.")
        return
    concepts = q["concepts"]
    if not 1 <= number <= len(concepts):
        print(f"There is no point {number} in this question (1 to {len(concepts)}).")
        return
    label, pts, _pat, _hint, more = concepts[number - 1]
    print(f"\nPoint {number}: {label} ({pts:g} pts)")
    print(more)


def parse_command(line):
    """Returns (command, argument) for a line that starts with a backslash."""
    text = line.strip()
    low = text.lower()
    if low == CMD_QUIT:
        return "quit", None
    if low == CMD_HINT:
        return "hint", None
    m = re.fullmatch(r"\\hint-(\d+)", text, re.IGNORECASE)
    if m:
        return "hint", int(m.group(1))
    m = re.fullmatch(r"\\more-(\d+)", text, re.IGNORECASE)
    if m:
        return "more", int(m.group(1))
    m = re.fullmatch(r"\\override-(\d+)", text, re.IGNORECASE)
    if m:
        return "toggle", int(m.group(1))
    m = re.fullmatch(r"\\override-score\s+(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return "setscore", float(m.group(1))
    m = re.fullmatch(r"\\review-(\d+)", text, re.IGNORECASE)
    if m:
        return "review", int(m.group(1))
    if low == CMD_REVIEW:
        return "review", None
    return "unknown", text


# ----------------------------------------------------------------------------
# Session state: each graded question is a dict "st" that can be edited later
# ----------------------------------------------------------------------------

def grade(kind, q, answer):
    """Grades an answer and returns the state dict used for feedback and overrides."""
    st = {
        "kind": kind,
        "mx": DEF_MAX if kind == "def" else q["max"],
        "label": q["term"] if kind == "def" else q["q"][:80],
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "override": None,   # a total set with \override-score, or None
        "edited": False,    # True once the user has changed anything
        "q": q,
        "answer": answer,
    }
    if kind == "def":
        score, hit, miss = grade_definition(q, answer)
        st.update(grader_score=score, hit=hit, miss=miss, earned=set(), concepts=[])
    else:
        _score, earned, _missed = grade_rubric(q, answer)
        st.update(earned={num for num, _, _ in earned}, concepts=q["concepts"])
    return st


def current_score(st):
    if st["override"] is not None:
        return st["override"]
    if st["kind"] == "def":
        return st["grader_score"]
    total = sum(c[1] for n, c in enumerate(st["concepts"], start=1) if n in st["earned"])
    return min(total, st["mx"])


def toggle_point(q, st, number):
    """Flips a rubric point between earned and missed. Returns True if it changed."""
    if st["kind"] == "def":
        print("Point overrides apply to short and long answers. For definitions, use \\override-score X.")
        return False
    if not 1 <= number <= len(q["concepts"]):
        print(f"There is no point {number} in this question (1 to {len(q['concepts'])}).")
        return False
    if number in st["earned"]:
        st["earned"].discard(number)
        state = "missed"
    else:
        st["earned"].add(number)
        state = "earned"
    st["override"] = None   # the score now follows the points again
    st["edited"] = True
    print(f"Point {number} is now marked as {state}. The score is recalculated from the points.")
    return True


def set_score(st, value):
    """Sets the total score directly. Returns True if it was accepted."""
    if value > st["mx"]:
        print(f"The maximum for this question is {st['mx']:g}. Enter a value from 0 to {st['mx']:g}.")
        return False
    st["override"] = value
    st["edited"] = True
    print(f"Score set to {value:g}.")
    return True


def show_feedback(q, st):
    kind, mx = st["kind"], st["mx"]
    score = current_score(st)
    v = verdict(score, mx)
    edited = " [edited by you]" if st["edited"] else ""
    print(f"\nScore: {score:.1f} / {mx:g} ({score / mx:.0%}), {v}{edited}")

    if kind == "def":
        print("Key words you used:  " + (", ".join(st["hit"]) if st["hit"] else "none"))
        print("Key words to add:    " + (", ".join(st["miss"][:12]) if st["miss"] else "none"))
        print(f"\nReference ({q['term']}): {q['back']}")
        print("\nType \\override-score X to change this score, or press Enter for the next question.")
        return

    earned_rows = [(n, c) for n, c in enumerate(q["concepts"], start=1) if n in st["earned"]]
    missed_rows = [(n, c) for n, c in enumerate(q["concepts"], start=1) if n not in st["earned"]]
    print("\nPoints earned:")
    for n, c in earned_rows:
        print(f"  ({n}) - {c[1]:g}  {c[0]}")
    if not earned_rows:
        print("  (none)")
    raw = sum(c[1] for _, c in earned_rows)
    if raw > mx and st["override"] is None:
        print(f"  (points above {mx:g} do not count, so the score is capped)")
    print("Points missed:")
    for n, c in missed_rows:
        print(f"  ({n}) - {c[1]:g}  {c[0]}")
    if not missed_rows:
        print("  (none, all points covered)")
    print("\nCommands: \\more-N explain point N, \\override-N flip point N, "
          "\\override-score X set the total, Enter for the next question.")


class Session:
    """Keeps every graded question this session and writes results.csv."""

    def __init__(self):
        self.prior = self._load_prior()
        self.records = []      # all graded questions this session
        self.set_records = []  # questions in the current set of six

    @staticmethod
    def _load_prior():
        if not os.path.exists(RESULTS):
            return []
        with open(RESULTS, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        if rows and rows[0] == RESULTS_HEADER:
            rows = rows[1:]
        return [r for r in rows if len(r) == 6]

    def add(self, st):
        self.records.append(st)
        self.set_records.append(st)
        self.save()

    def save(self):
        with open(RESULTS, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(RESULTS_HEADER)
            w.writerows(self.prior)
            for st in self.records:
                score = current_score(st)
                w.writerow([st["time"], st["kind"], st["label"], round(score, 2),
                            st["mx"], verdict(score, st["mx"])])


def print_summary(records, title):
    print(f"\n==== {title} ====")
    if not records:
        print("No questions answered.")
        return
    print(f"Questions answered: {len(records)}")
    for kind in ["sa", "def", "la"]:
        pcts = [current_score(r) / r["mx"] for r in records if r["kind"] == kind]
        if pcts:
            avg = sum(pcts) / len(pcts)
            print(f"{KIND_LABEL[kind]:<14} answered {len(pcts):>2}   average {avg:.0%}")


def feedback_loop(q, st, session):
    """
    Handles \\more-N, \\override-N, \\override-score X until the user presses
    Enter (next question) or types \\quit. Returns False if the session should end.
    """
    while True:
        try:
            line = input()
        except EOFError:
            return False
        s = line.strip()
        if not s:
            return True
        if not s.startswith("\\"):
            print("Type a command, or press Enter for the next question.")
            continue
        cmd, arg = parse_command(s)
        if cmd == "quit":
            return False
        if cmd == "more":
            show_more(q, st["kind"], arg)
        elif cmd == "toggle":
            if toggle_point(q, st, arg):
                session.save()
                show_feedback(q, st)
        elif cmd == "setscore":
            if set_score(st, arg):
                session.save()
                show_feedback(q, st)
        elif cmd == "hint":
            print("Hints are shown before you submit an answer.")
        else:
            print(f"Unknown command: {arg}. Use \\more-N, \\override-N, \\override-score X, or Enter.")


def read_answer(q, kind):
    """
    Reads the answer. Returns the answer text, or None if the user typed \\quit.
    Handles \\hint and \\hint-N inline without submitting.
    """
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            return None
        stripped = line.strip()
        if stripped.startswith("\\"):
            cmd, arg = parse_command(stripped)
            if cmd == "quit":
                return None
            if cmd == "hint":
                if kind == "def":
                    print("Hints are for short and long answer questions.")
                else:
                    show_hints(q, arg)
            elif cmd in ("more", "toggle", "setscore"):
                print("Explanations and overrides are available after you submit your answer.")
            elif cmd == "review":
                print("Review is available after you finish a set of six questions.")
            else:
                print(f"Unknown command: {arg}. Available: \\hint, \\hint-N, \\quit")
            continue
        if not stripped:
            if lines:
                break
            continue
        lines.append(stripped)
    return " ".join(lines)


def print_set_list(set_sts):
    print("Questions in this set:")
    for i, st in enumerate(set_sts, start=1):
        score = current_score(st)
        print(f"  {i}. {KIND_LABEL[st['kind']]:<12} {score:.1f}/{st['mx']:g}  {st['label'][:60]}")


def show_review(st, number):
    """Read-only replay of a graded question: question, your answer, and the points."""
    kind, mx, q = st["kind"], st["mx"], st["q"]
    score = current_score(st)
    edited = " [edited by you]" if st["edited"] else ""
    print(f"\n--- Review {number}: {KIND_LABEL[kind]} ({mx:g} pts) ---")
    print(f"Question: {'Define: ' + q['term'] if kind == 'def' else q['q']}")
    print(f"\nYour answer:\n{st['answer']}")
    print(f"\nScore: {score:.1f} / {mx:g} ({score / mx:.0%}), {verdict(score, mx)}{edited}")
    if kind == "def":
        print("Key words you used:  " + (", ".join(st["hit"]) if st["hit"] else "none"))
        print("Key words to add:    " + (", ".join(st["miss"][:12]) if st["miss"] else "none"))
        print(f"\nReference: {q['back']}")
    else:
        earned_rows = [(n, c) for n, c in enumerate(q["concepts"], start=1) if n in st["earned"]]
        missed_rows = [(n, c) for n, c in enumerate(q["concepts"], start=1) if n not in st["earned"]]
        print("\nPoints earned:")
        for n, c in earned_rows:
            print(f"  ({n}) - {c[1]:g}  {c[0]}")
        if not earned_rows:
            print("  (none)")
        print("Points missed:")
        for n, c in missed_rows:
            print(f"  ({n}) - {c[1]:g}  {c[0]}")
        if not missed_rows:
            print("  (none, all points covered)")
    if kind != "def":
        print("Type \\more-N to explain a point of this question, \\review to list the set, or Enter to continue.")
    print("--- end of review ---\n")


def set_review_loop(set_sts):
    """
    Pauses after a set so the user can read the results. \\review-N replays a
    question, \\review lists the set again, Enter continues, \\quit ends the session.
    Returns False if the session should end.
    """
    print("Take your time with the set results. Commands:")
    print("  \\review-N  replay question N from this set (1 to " + str(len(set_sts)) + ")")
    print("  \\more-N    explain point N of the question you last reviewed")
    print("  \\review    show the list again")
    print("  Enter      continue to the next set")
    print("  \\quit      finish the session")
    current = None  # number of the question shown by the last \\review-N
    while True:
        try:
            line = input()
        except EOFError:
            return False
        s = line.strip()
        if not s:
            return True
        if not s.startswith("\\"):
            print("Type \\review-N, \\review, or press Enter to continue.")
            continue
        cmd, arg = parse_command(s)
        if cmd == "quit":
            return False
        if cmd == "review":
            if arg is None:
                print_set_list(set_sts)
            elif 1 <= arg <= len(set_sts):
                current = arg
                show_review(set_sts[arg - 1], arg)
            else:
                print(f"There is no question {arg} in this set (1 to {len(set_sts)}).")
        elif cmd == "more":
            if current is None:
                print("Use \\review-N first, then \\more-N explains a point of that question.")
            else:
                st = set_sts[current - 1]
                print(f"(Question {current})")
                show_more(st["q"], st["kind"], arg)
        else:
            print(f"Unknown command: {arg}. Use \\review-N, \\review, or press Enter.")


def main():
    defs = load_definitions()
    if not defs:
        print("flashcards.csv not found next to exam_app.py. Put it in the same folder and rerun.")
        return
    pools = {
        "sa": Pool(SA),
        "def": Pool(defs),
        "la": Pool(LA),
    }
    session = Session()
    block, n, set_no = [], 0, 1

    print("Practice exam. One question at a time, graded as soon as you submit.")
    print("Type your answer over any number of lines, then press Enter on a blank line.")
    print("Commands:  \\hint (all hints)   \\hint-N (one hint)   \\quit (finish)")
    print("After grading:  \\more-N (explain point N)   \\override-N (flip point N)")
    print("                \\override-score X (set the total)   Enter (next question)")
    print("A summary appears after every set of six questions.\n")

    try:
        while True:
            if not block:
                block = BLOCK[:]
                random.shuffle(block)
            kind = block.pop()
            q = pools[kind].next()
            n += 1

            print("-" * 70)
            if kind == "def":
                print(f"[{n}] {KIND_LABEL[kind]} (5 pts)\nDefine: {q['term']}")
            else:
                print(f"[{n}] {KIND_LABEL[kind]} ({q['max']:g} pts)\n{q['q']}")
            print("\nYour answer (\\hint for hints, blank line to submit):")

            answer = read_answer(q, kind)
            if answer is None:
                break
            st = grade(kind, q, answer)
            show_feedback(q, st)
            session.add(st)
            if not feedback_loop(q, st, session):
                break
            print()
            if len(session.set_records) == len(BLOCK):
                set_sts = session.set_records
                print_summary(set_sts, f"Set {set_no} complete")
                print()
                print_set_list(set_sts)
                print()
                if not set_review_loop(set_sts):
                    break
                print()
                session.set_records = []
                set_no += 1
    except (KeyboardInterrupt, EOFError):
        pass

    print_summary(session.records, "Session summary")
    print("Results saved to", RESULTS)


if __name__ == "__main__":
    main()
