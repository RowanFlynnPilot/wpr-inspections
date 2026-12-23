// Plain-language notes on food code sections, written by WPR.
//
// NEEDS AN EDITOR'S READ BEFORE LAUNCH (see DECISIONS.md, "Rule explainers").
// Each entry says what the rule covers. It never says how serious a
// violation is: severity is the county's category, shown beside it.
//
// Keyed by section number as the county prints it, without the paragraph
// letters: "3-501.16 (A) (2) AND (B)" is looked up as "3-501.16".
// Numbering follows the FDA Food Code, which the Wisconsin Food Code adopts.

export const RULES = {
  '2-101.11': ['Person in charge', 'Someone responsible for food safety must be present whenever the kitchen is operating.'],
  '2-102.11': ['Food safety knowledge', 'The person in charge must be able to show they know the food safety rules that apply to the operation.'],
  '2-102.12': ['Certified food protection manager', 'At least one employee with management responsibility must hold a food protection manager certification.'],
  '2-103.11': ['Duties of the person in charge', 'The person in charge must make sure staff follow the rules on handwashing, temperatures, cleaning and illness.'],
  '2-201.11': ['Reporting illness', 'Employees must tell the person in charge about certain symptoms and illnesses, and sick employees must be kept away from food.'],
  '2-301.11': ['Clean hands', 'Food employees must keep their hands and exposed arms clean.'],
  '2-301.12': ['How to wash hands', 'Handwashing must take at least 20 seconds with soap and running water.'],
  '2-301.14': ['When to wash hands', 'Employees must wash their hands before handling food and after anything that could contaminate them, such as touching raw meat or using the restroom.'],
  '2-301.15': ['Where to wash hands', 'Hands must be washed at a handwashing sink, not at a sink used for food or dishes.'],
  '2-401.11': ['Eating, drinking and tobacco', 'Employees may eat, drink or use tobacco only in areas where food, equipment and utensils cannot be contaminated.'],
  '2-402.11': ['Hair restraints', 'Employees who work with food must wear a hat, hairnet or similar covering.'],
  '2-501.11': ['Cleanup after vomiting or diarrhea', 'The establishment must have written procedures for cleaning up after someone vomits or has diarrhea on the premises.'],
  '3-101.11': ['Safe, unspoiled food', 'Food must be safe to eat, unadulterated and honestly presented.'],
  '3-201.11': ['Approved sources', 'Food must come from sources that comply with food safety law.'],
  '3-301.11': ['Bare-hand contact', 'Employees may not touch ready-to-eat food with bare hands. They must use gloves, tongs, deli paper or similar.'],
  '3-302.11': ['Keeping foods separate', 'Raw animal foods must be stored and prepared apart from ready-to-eat food, and food must be covered or wrapped, to prevent cross-contamination.'],
  '3-302.12': ['Labeling food containers', 'Containers of food that is not easy to recognize, such as flour, salt or oils, must be labeled with the name of the food.'],
  '3-304.12': ['Utensils in use', 'Between uses, serving and prep utensils must be stored in a way that keeps them and the food clean.'],
  '3-304.14': ['Wiping cloths', 'Cloths used to wipe counters and equipment must be kept in sanitizer between uses and used for nothing else.'],
  '3-305.11': ['Food storage', 'Food must be stored in a clean, dry place, at least 6 inches off the floor and away from contamination.'],
  '3-401.11': ['Cooking temperatures', 'Raw animal foods such as poultry, ground meat, eggs and fish must be cooked to set minimum temperatures.'],
  '3-403.11': ['Reheating', 'Cooked food that is reheated to be held hot must reach 165 F within two hours.'],
  '3-501.13': ['Thawing', 'Frozen food must be thawed in a refrigerator, under cold running water, in a microwave or as part of cooking.'],
  '3-501.14': ['Cooling cooked food', 'Cooked food must be cooled from 135 F to 70 F within two hours, and to 41 F within six hours in total.'],
  '3-501.15': ['Cooling methods', 'Food must be cooled using methods that work quickly, such as shallow pans, ice baths or smaller portions.'],
  '3-501.16': ['Hot and cold holding', 'Food that needs temperature control must be held at 135 F or above, or at 41 F or below.'],
  '3-501.17': ['Date marking', 'Ready-to-eat food that needs refrigeration and is kept more than 24 hours must be marked with a use-by date no more than seven days out.'],
  '3-501.18': ['Discarding dated food', 'Ready-to-eat food that is past its marked date, or has no date when one is required, must be thrown out.'],
  '3-501.19': ['Using time instead of temperature', 'If food is kept safe by limiting time out of temperature control, the establishment must have written procedures and mark the time.'],
  '3-602.11': ['Food labels', 'Packaged food must be labeled with its name, ingredients and major allergens.'],
  '3-603.11': ['Consumer advisory', 'Menus must tell customers when animal foods such as eggs, beef or fish are served raw or undercooked.'],
  '4-101.11': ['Safe materials', 'Materials that touch food must be durable, safe and unable to pass harmful substances, colors or tastes to food.'],
  '4-202.11': ['Cleanable food-contact surfaces', 'Surfaces that touch food must be smooth and free of cracks, chips and pits so they can be cleaned.'],
  '4-204.112': ['Thermometers in coolers and warmers', 'Refrigerators and hot-holding units must have a thermometer that is easy to read.'],
  '4-301.12': ['Dishwashing sinks', 'A sink with at least three compartments must be provided for washing, rinsing and sanitizing by hand.'],
  '4-302.12': ['Food thermometers', 'A food thermometer must be available and easy for staff to reach.'],
  '4-302.14': ['Sanitizer test kits', 'A test kit must be on hand to measure the strength of the sanitizing solution.'],
  '4-501.11': ['Equipment in good repair', 'Equipment must be kept in good repair and working as intended.'],
  '4-501.114': ['Sanitizer strength', 'Chemical sanitizer must be mixed at the right concentration to work.'],
  '4-601.11': ['Clean equipment and utensils', 'Surfaces that touch food must be clean to sight and touch, and other equipment surfaces kept free of built-up dust, dirt and food residue.'],
  '4-602.11': ['How often to clean food-contact surfaces', 'Surfaces and utensils that touch food must be cleaned between uses with different foods and at set intervals during use.'],
  '4-602.13': ['How often to clean other surfaces', 'Equipment surfaces that do not touch food must be cleaned often enough to prevent buildup.'],
  '4-702.11': ['Sanitizing before use', 'Utensils and surfaces that touch food must be sanitized after they are cleaned and before they are used.'],
  '4-901.11': ['Air drying', 'Washed equipment and utensils must be left to air dry, not dried with a cloth.'],
  '4-903.11': ['Storing clean equipment', 'Clean equipment, utensils, linens and single-use items must be stored in a clean, dry place off the floor.'],
  '5-202.12': ['Handwashing sink water', 'Handwashing sinks must supply warm water.'],
  '5-203.14': ['Backflow prevention', 'Plumbing must have devices that stop dirty water from flowing back into the clean water supply.'],
  '5-205.11': ['Handwashing sink access', 'Handwashing sinks must be kept clear and used only for washing hands.'],
  '5-205.15': ['Plumbing in good repair', 'Plumbing must be maintained in good repair.'],
  '5-501.113': ['Covered waste containers', 'Trash containers and dumpsters must be kept covered.'],
  '6-101.11': ['Floors, walls and ceilings', 'Floor, wall and ceiling surfaces must be smooth, durable and easy to clean.'],
  '6-201.11': ['Cleanable floors, walls and ceilings', 'Floors, walls and ceilings must be built so they can be cleaned easily.'],
  '6-202.11': ['Light shields', 'Light bulbs over food, clean equipment and utensils must be shielded or shatter-resistant.'],
  '6-202.15': ['Doors and outside openings', 'Outside doors and openings must close tightly to keep out insects and rodents.'],
  '6-301.11': ['Soap at handwashing sinks', 'Every handwashing sink must have soap.'],
  '6-301.12': ['Hand drying', 'Every handwashing sink must have paper towels or another approved way to dry hands.'],
  '6-301.14': ['Handwashing signs', 'A sign reminding employees to wash their hands must be posted at handwashing sinks they use.'],
  '6-303.11': ['Lighting', 'Work areas must have enough light.'],
  '6-501.11': ['Building in good repair', 'The building and its fixtures must be kept in good repair.'],
  '6-501.12': ['Cleaning the building', 'Floors, walls, ceilings and fixtures must be cleaned as often as needed to keep them clean.'],
  '6-501.111': ['Pest control', 'The premises must be kept free of insects, rodents and other pests.'],
  '6-501.114': ['Clutter', 'The premises must be free of litter and of items that are not needed for the operation.'],
  '6-501.16': ['Drying mops', 'Mops must be hung or placed to air dry after use.'],
  '7-102.11': ['Labeling chemicals', 'Spray bottles and other working containers of cleaners and chemicals must be labeled with what they hold.'],
  '7-201.11': ['Storing chemicals', 'Cleaners and other toxic materials must be stored apart from and below food, equipment and utensils.'],
  '7-202.12': ['Using chemicals', 'Chemicals must be used according to the law and the manufacturer\'s label.'],
}

/** "3-501.16 (A) (2) AND (B)" -> "3-501.16" */
export function sectionOf(code) {
  const match = /^\d+-\d+\.\d+/.exec(code.trim())
  return match ? match[0] : null
}

// Paragraphs of one section that the county cites separately and that would
// otherwise share a short name in the "cited most often" list.
const PARAGRAPHS = {
  '3-501.16 (A) (1)': 'Hot holding',
  '3-501.16 (A) (2)': 'Cold holding',
}

/** { name, covers } for a county code string, or null when WPR has no note for it. */
export function explainRule(code) {
  const rule = RULES[sectionOf(code)]
  if (!rule) return null
  const paragraph = Object.keys(PARAGRAPHS).find((start) => code.trim().startsWith(start))
  return { name: paragraph ? PARAGRAPHS[paragraph] : rule[0], covers: rule[1] }
}
