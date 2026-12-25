Frostfall Awareness - Warm Clothing
===================================

Frostfall only tracks your own warmth. Frostfall Awareness estimates how cold the people around you feel
from the air and what they wear, and that estimate drives three things:

  - how their cold is described to SkyrimNet's AI,
  - whether they get Frostfall's frost look,
  - whether they shiver (the optional Cold Shiver animations) and can be warmed by others.

Clothing tagged as warm holds that cold off:

  FFA_WarmClothing      one step warmer
  FFA_VeryWarmClothing  two steps warmer

Only the warmest item someone wears counts; two warm items do not add up. While you are Chilly or
worse, the AI is told about the item (for example "her Fur Cloak holds off some of the cold"), even
when it alone is keeping that person from feeling the cold.

Your own warmth is untouched: Frostfall already counts what you wear.


What this file does
-------------------

FrostfallAwareness_WarmClothing_KID.ini is read by Keyword Item Distributor (KID) at startup. It
creates the two keywords and adds them to armor and clothing. No plugin is involved, so it is safe to
add, edit or remove at any time; changes apply the next time you start the game.

The starter tags are deliberately conservative:

  - Any cloak                         FFA_WarmClothing
  - Fur hoods                         FFA_WarmClothing
  - Fur, pelt and bear cloaks         FFA_VeryWarmClothing (fur-trimmed cloaks stay one step)
  - Stormcloak gear is left out, because "Stormcloak" contains the word "cloak".

After starting the game, Documents\My Games\Skyrim Special Edition\SKSE\po3_KeywordItemDistributor.log
lists each line and how many items it tagged.


Tagging other clothing
----------------------

Add lines to this file, or better, to a file of your own (any name containing _KID, placed in Data\,
for example MyWarmGear_KID.ini) so an update of Frostfall Awareness never overwrites your changes.

Every line has the shape:

  Keyword = <FFA_WarmClothing or FFA_VeryWarmClothing>|Armor|<which items>

Ways to pick the items:

  *Text          name, EditorID or keyword contains Text (any case)
  -*Text         leave out anything containing Text
  A+B            the item must match every part
  A,B            either one (several groups are alternatives)
  Exact Name     an item named exactly this (or with exactly this EditorID)
  MyMod.esp      every armor that MyMod.esp adds
  0x1234~MyMod.esp   one specific item by FormID

Examples:

  ; Everything named "Robe" or "Robes" is a little warm, but not the College's light robes
  Keyword = FFA_WarmClothing|Armor|*Robe,-*College

  ; Every item a cloak mod adds, whatever it is called
  Keyword = FFA_WarmClothing|Armor|Cloaks&Capes SMP.esp

  ; Fur body armor and fur boots count as very warm (ArmorCuirass and ArmorBoots are vanilla keywords;
  ; naming a keyword requires the item to carry it)
  Keyword = FFA_VeryWarmClothing|Armor|*Fur+ArmorCuirass,*Fur+ArmorBoots

  ; One particular coat
  Keyword = FFA_VeryWarmClothing|Armor|0x812~MyWinterCoats.esp

  ; Hoods worn in the hair slot (slot 31), using KID's slot trait in the fourth section
  Keyword = FFA_WarmClothing|Armor|*Hood|31

Keep in mind:

  - "Cloak" also matches "Stormcloak", "Fur" matches "Furnace": add -*Stormcloak and the like.
  - *Text also matches an item's keywords, so *Fur can catch items whose keywords mention fur.
  - Write no spaces next to the | separators, and do not add [Section] headers.
  - A line KID cannot read is skipped silently; check the KID log after starting the game.
  - Removing a tag later is just deleting the line: nothing is saved in your game.
