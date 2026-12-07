# Aurora Terraforming Planner user guide

Windows x64 · v1.1.1 · [Download the illustrated PDF](Aurora-Terraforming-Planner-v1.1.1-User-Guide.pdf?raw=1)

## Open a campaign

Use the planner to find out whether a world can support your species, which gas orders it would take and when to change them. It opens your Aurora save **read-only** and calculates locally. You issue the orders in Aurora. No account, API key or internet connection is required.

### Try your first forecast

1. Extract the entire Windows x64 ZIP into one folder. Open **AuroraTerraforming.exe** from that folder. Keep the accompanying files together. The launcher uses an installed Microsoft Edge or Google Chrome window and includes the calculation engine. You can use it offline.
2. Choose **Try an example**. The fictional Lumen campaign opens on Morrow with a forecast already calculated. Look for **Recommended plan**, then **Orders to enter in Aurora**. You can run every example in this guide without opening your own save.
3. To explore another body, select Rime, Morrow’s tidally locked moon. Choose **Calculate plan** to see how its atmosphere, water and colony cost change the orders.

![Choose Try an example for Morrow, or Open Aurora save for a campaign on your PC.](figures/welcome.png)

### Use your own campaign

Save the game in Aurora. Choose **Open Aurora save**, browse to **AuroraDB.db** in your Aurora folder, then choose **Campaign**, **Civilisation** and **Load campaign**. Only player-controlled civilisations are selectable. **Cancel** returns you to the previous screen. Check the campaign name, civilisation, game date and database filename in the session bar.

The header’s **User guide** opens the bundled PDF in a separate window. You can also open the PDF from the extracted app folder. For keyboard navigation, press Tab to reveal **Skip to planner**, then Enter to reach the main content. Closing the planner ends the session. A fresh launch starts at **Choose a campaign**.

## Choose a world and colony

Under **Choose a world**, select a **System** known to the chosen civilisation. Use **Star** to narrow a multiple-star system or leave it unselected to see the system’s bodies. Choose **Body**. The species and game date below the selector tell you whose tolerances and which saved conditions the planner is using.

![Morrow in Lumen A. The selected body's note explains where its current colony cost came from.](figures/world.png)

### Read the body list

Planets appear in orbital order, with each body’s moons directly beneath their parent in orbital order. The planner uses distance where older records lack an orbit number. Asteroids follow the planets and moons. Comets come last. Consult **CC** beside each body to compare its current colony cost for the planning species.

| Body label | How to read it |
| --- | --- |
| A number, or **≈** before a number | A recorded or estimated CC. Read the note below the selector for its basis. If a saved colony value differs, the planner can show both. |
| **unknown** or **N/A** | Unknown means a cost could not be established. N/A marks a body classified as unsuitable. Select it to read the specific reason. |
| **LGR** | Gravity is below the species’ normal range, but at least 0.1 g. Atmospheric terraforming may still be possible. |
| **LG** or **N** | Gravity is below 0.1 g. LG is also below the species’ range. N is within that range. Aurora blocks atmospheric terraforming below 0.1 g even if the selector shows a numeric CC. |

### Check who is already running an order

**Current order** shows the colony, gas, direction and pressure limit recorded in the save, when available. If multiple colonies share the body, use **Colony running the order** under **Planning targets**. The forecast uses that colony’s output. Every colony acts on the same atmosphere, so stop or coordinate overlapping orders in Aurora before following the sequence.

Changing bodies clears the previous result, operating-colony choice and planned ground count. Your other targets and fleet-alarm preference carry across. Check them before calculating for the next world.

## Set environmental targets

Start with **Maximum colony cost**. Add a water or temperature target when the outcome matters to you, such as maintaining a sea or making a forest eligible. Leave optional fields blank for a first pass. Choose **Calculate plan** after editing.

![Morrow with 30% water and a 14 °C ideal. These controls set the endpoint used in the worked example.](figures/targets.png)

| Planning target | What to enter and how the planner uses it |
| --- | --- |
| **Maximum colony cost** | Required. Enter 0–100. The default, 0, asks for conditions the species can inhabit without an environmental infrastructure penalty. A higher number sets the highest acceptable CC. |
| **Target water coverage (%)** | Enter 0–100 for a specific surface coverage. Blank selects **Automatic** and the forecast shows the percentage it chose. For a typical oxygen-breathing species at CC 0, automatic aims for at least 20% and keeps higher starting coverage. Entering 0 explicitly asks for a dry world. |
| **Ideal final temperature (°C)** | Optional. Enter −273.15 to 2,000 °C. Blank lets the planner seek a climate compatible with the cost goal. The forecast treats a result within 0.1 °C of the ideal as reached. The water tolerance is 0.1 percentage points. |

### Choose an atmosphere preference

| Preference | When to choose it |
| --- | --- |
| **Fastest** | Find the quickest modelled route that satisfies your targets. This is the default. |
| **Preserve native mix** | Retain as much compatible native gas as the model can while meeting the targets. Compare the current and projected gas tables to see what survives. |
| **Distinctive mix** | Seek a different mixture of buffer gases. This can produce orders on a world whose present climate already meets your other targets. |

**Orbital planning basis** determines where the targets apply. **Planned turn length (days)**, **Planned ground facilities (optional)** and **Use fleet alarms for water orders** affect how the colony can reach them. An edited forecast stays visible with **Inputs changed. Calculate again to update this plan.** Recalculate before copying a reminder or choosing a terrain.

## Choose the orbital planning basis

Use **Whole orbit (highest colony cost)** for a settlement you want to support year-round. A fixed point is useful if you want to model a particular part of an eccentric orbit. On those forecasts, compare the point result with **Highest colony cost across the orbit** before sizing infrastructure.

| Orbital planning basis | How to interpret the result |
| --- | --- |
| **Whole orbit (highest colony cost)** | Assesses the most demanding part of the orbit. If you specify an ideal temperature, it applies at the midpoint in distance when orbital data is available. If the save lacks the extremes, the model falls back to the saved position and flags this limitation. |
| **Nearest point (periapsis)** | Evaluates climate, colony cost and infrastructure support at the closest approach to the star. Use this to inspect the near end of the temperature range. |
| **Farthest point (apoapsis)** | Evaluates those measures at the greatest distance. Compare it with periapsis to see how much a seasonal change matters. |
| **Midpoint in orbital distance** | Evaluates halfway between the nearest and farthest distances. It measures distance. On an eccentric orbit the body can spend substantially different amounts of time on each side of that point. |
| **Best orbital compromise** | Prioritises the lowest modelled peak colony cost. It then identifies a reference position with favourable local cost and a temperature near the ideal, if set. Infrastructure support uses the peak cost. |

### Read the position on the result

The **Orbital basis** line identifies the chosen position and its distance in astronomical units (AU), where known. A compromise can also show the percentage of the distance range measured from periapsis. In the comparison table, **Before work at planning point** lets you compare the same position before and after the gas orders. Use this column to separate a change caused by terraforming from a change caused by looking at a different part of the orbit.

A fixed point or compromise needs orbital readings. If the requested point is unavailable, try **Whole orbit** and check **Forecast assumptions and limits** for the basis it could use.

## Inspect terraforming capacity

Expand **Terraforming capacity in the save** before assuming that a slow project needs more installations. The heading **Synced terraforming capacity** gives the operating colony’s output in atmospheres per game year. The totals for ground installations and orbital modules describe the entire body.

![Tern Anchorage supplies 0.0570462189 atm/year in the saved example. Open its colony entry to trace the rate.](figures/capacity-summary.png)

| Where to look | What the readings tell you |
| --- | --- |
| **Civilisation tech per unit**, **Campaign terraforming speed**, **Body size vs Earth** | Technology sets the underlying rate. Campaign speed and surface area modify how much pressure that output changes on this body. The same equipment can deliver different atm/year on two worlds. |
| Expand the colony → **Ground installations** | Compare installation type, count, terraforming value and workforce per unit with workforce required and supported. Click any column heading to sort, then click again to reverse. Workforce figures are in millions. |
| Colony workforce and modifiers | Available labour is shared with other installations and shipyards. Check staffing, efficiency, planetary and sector governors, radiation, unrest/stability and political status. Effective capacity and atm/year show what the colony can actually deliver. |
| **Orbital terraformers** → expand a ship | Check its fleet, working/fitted and damaged modules, staffed/required crew, crew modifier, commander and naval administration. Effective orbital capacity expresses the result in equivalent working modules. |
| **Naval command bonuses** | Where records are available, inspect each command, the commander’s contribution, the weight applied, jump distance and range. A command can be vacant, ineffective, out of range or of unknown effectiveness. |

Ships can be **Assigned to this colony**, **Eligible to join on the next update**, or have an unconfirmed assignment. Check the relevant ship in Aurora before relying on its output. A figure marked **estimate** uses the available crew, damage, workforce or command records. **Unavailable** means the planner lacks that reading. Refresh after Aurora records the change.

## Compare facilities and turn lengths

Use **Planned ground facilities (optional)** to answer “How long if I operate this many fully staffed standard facilities here?” Enter a whole-number **total** for the selected colony. The field models the operational project. Its finish date assumes the facilities are already available.

| Entry | Capacity used |
| --- | --- |
| **Blank** | Saved ground facilities with their actual workforce and applicable modifiers, plus the saved orbital contribution. |
| **0** | Orbital output alone. If no working orbital capacity is available and atmospheric changes are needed, the site has no output. |
| **Positive whole number** | Replaces the saved ground setup with that many fully staffed standard facilities. Site modifiers and saved orbital capacity still apply. A prospective site without a colony uses the assumptions shown in the forecast. |

With an override, the result separates **Rate from saved setup**, **Planned ground output**, **Orbital output** and **Planned total output**. Selecting a different body or operating colony clears the count. Clear the field and calculate again to return to the saved workforce.

### Plan the construction updates

Enter your usual game advance under **Planned turn length (days)**, from one second expressed in days (1/86,400) up to 3,650 days. Blank uses the timing available in the save. Look for **Recent update**, **Game minimum** and **Already elapsed**. Short advances can accumulate before a construction update. The result distinguishes time to the first update, the amount of output it contains and the later effective interval when these differ.

### Morrow with 30% water and 14 °C

With CC 0, **Whole orbit**, **Fastest**, saved cadence and alarms off, change only the ground total and recalculate each time.

| Ground total | Total atm/year | Forecast years |
| --- | --- | --- |
| Blank (96 saved) | 0.0570462 | 7.798 |
| 192 fully staffed | 0.1077540 | 4.128 |
| 0 (12 orbital modules only) | 0.0063385 | 69.855 |

Changing the rate also changes the size of each water dose. In these first two runs the Water Vapour cutoff changes from **0.00684** to **0.03209657** atm. Always take order values from the run you intend to execute.

## Read the forecast and its limits

Check the heading before using the duration. A fast route can miss a target, and a viable environment may already exist.

| Result | What to do |
| --- | --- |
| **Recommended plan** | The model reaches the targets. Check the route, finish date, operating colony and update timing, then read the steps. **Current atmosphere**, zero years, means the present environment already qualifies. |
| **Closest modelled plan** | Compare the achieved values with the request. Read the reason under the orbital basis and **What limits the result** when shown. Decide whether to accept the achieved environment, change a target or recalculate with alarms for a missing water cutoff. |
| **No viable terraforming plan** | The planner has no workable route or the body is physically unsuitable. Read the reason. More facilities cannot change a gravity limit or create a solid surface. |
| **Forecast unavailable** | There is insufficient information or usable capacity for this calculation. Follow the stated reason. Check the save, operating site, orbital basis and facility count as applicable. |

### Compare the routes

The planner evaluates **Water first**, **Climate first** and **Water in stages**. These differ in when the water work occurs relative to the atmospheric changes. The last can split water work across the sequence. Expand **Other evaluated routes** for the modelled durations. **Targets unmet** marks a route that falls short. The list is for comparison. Change inputs or the atmosphere preference and recalculate to obtain a different set of orders.

### Find out what blocked the target

The largest applicable penalty sets the environmental cost before the species’ colonisation modifier. Check temperature, total pressure, breathing-gas pressure and fraction, toxic gas concentration, water and gravity. For example, a dry world can impose a minimum cost for an oxygen-breathing species. An ideal temperature outside the species’ tolerance can conflict with CC 0. Below-normal gravity can set a cost floor even with a suitable atmosphere.

Expand **Forecast assumptions and limits** for the caveats specific to this run. Technology and output are held constant. Staffing changes, interruptions, orbital information, gas phase changes and different construction intervals can shift a milestone or cutoff. Compare the next saved readings with the expected checkpoint before advancing.

## Compare the environment and population

In **Environmental and population forecast**, read across each row. **Current estimate** describes the starting world. When a planning point is available, **Before work at planning point** shows its starting conditions and **Projected at planning point** shows its result. Otherwise the endpoint is headed **Projected**. A dash can mark a comparison that does not apply.

| Measure | What decision it supports |
| --- | --- |
| **Colony cost at orbital position** and **Highest colony cost across the orbit** | Check whether the site reaches the cost ceiling locally and year-round. The most demanding season can still require infrastructure. |
| **Water coverage** and **Water phase** | Check the extent of surface water and whether the forecast describes ice, liquid or vapour. Water can condense or evaporate as the atmosphere changes, including after a water order stops. |
| **Temperature** and **Atmospheric pressure** | Compare the achieved climate with the ideal and the total pressure with what the species can tolerate. Use the gas tables for the pressure of a single gas. |
| **Planetary surface capacity** | Maximum surface population, in millions, under these conditions. The model divides this capacity by five for a tidally locked planet. Moons are exempt from that adjustment. Water coverage above 75% also reduces the land available. |
| **Population supported by infrastructure** | Population the saved infrastructure can support at the modelled cost, in millions, subject to the surface ceiling. Low gravity can double ordinary infrastructure requirements. A higher planetary ceiling alone does not provide extra infrastructure. |

### Inspect the gas mix

Expand **Atmospheric gas breakdown**. Compare **Current gases** with **Projected gases** or **Projected gases at planning point**. The pressure belongs to the individual gas. **Frozen** identifies material frozen out of the atmosphere, which matters for pressure, breathing gas and terrain eligibility.

Select **Gas** or **Partial pressure** to sort each gas table independently. Select the same heading again to reverse the order. **Measure** sorts the environmental table by name, and the ground-installation table sorts by each of its headings. Missing sort values follow populated ones. The numbered gas-order table stays in execution order.

## Enter the gas orders in Aurora

Use **Orders to enter in Aurora** from the current forecast. Find the operating colony in Aurora and open **Economics → Environment**. Follow the rows from top to bottom, including any waits.

| Planner entry | Action in Aurora |
| --- | --- |
| **Add** and a named gas | Select that gas and tick **Add Gas to Atmosphere**. Enter the value from **Maximum Atm and checkpoints** with all displayed digits. |
| **Remove** and a named gas | Select the gas and clear **Add Gas to Atmosphere**. Enter the listed cutoff or follow the manual stopping instruction in that row. |
| **Maximum Atm** | The absolute target partial pressure of the selected gas, in atmospheres. For example, a target of 0.1 atm for Oxygen refers to oxygen alone. A separate water-transfer equivalent estimates how much material moves through the process. |
| **0 atm (no automatic stop)** | The order continues until you intervene. Follow the row’s checkpoint or fleet-message instructions. |
| **Wait / Water settling** | Let game time pass while water settles. Use the elapsed time and forecast readings to decide when to check the colony. This row requires no new gas order. |

Each row gives its own **Elapsed** game years and, when known, its calendar finish date. The date includes the preceding steps. Use its cost and water coverage to check progress. The cost column shows the peak cost for Whole orbit or Best orbital compromise and the local cost for a fixed point.

### When Aurora stops a water order

A positive water cutoff is checked on a construction update after Aurora applies the dose. Check **Hydro Extent** (surface water coverage) and the remaining **Water Vapour** partial pressure against **Forecast at stop**. Aurora records a **Terraforming Report** for an addition or **Gas Removed** for a removal. Water can keep settling during later orders, so the stop reading may differ from the final coverage.

**No usable cutoff** means the planner could not give an automatic pressure stop for that stage. Later timings can be unavailable. Turn on fleet alarms and recalculate before trying the sequence.

## Use fleet alarms for water orders

Choose **Use fleet alarms for water orders** when a water stage needs a timed manual stop or you want Aurora to prompt you to inspect the colony. Toggling the option updates an otherwise current forecast automatically. If you have also edited a field, choose **Calculate plan**.

1. Find the timed water step and its matching entry under **Fleet message alarms**. Note the step number, gas, direction, expected Hydro Extent, residual vapour and estimated alarm date.
2. When that particular stage starts, issue the colony’s water order with the **Maximum Atm** shown. A timed order uses **0 atm (no automatic stop)**.
3. In Aurora, give an available fleet a one-off **Send Message** order at its current location. Leave **Cycle Moves** off. Use **Copy delay** for **Order Delay (seconds)** and **Copy message** for **Message Text**. If clipboard access fails, select the displayed text and press **Ctrl+C**.
4. At the message, check the actual Hydro Extent and Water Vapour against the forecast. Stop the colony order or switch to the next one yourself. For another timed stage, start its own delay when that stage begins.

![A reminder for Morrow's first water step. Copy the two fields when the step starts.](figures/fleet-alarm.png)

With alarms enabled, cold and warm water stages use timed reminders. A hot world where water remains vapour can still use a positive pressure cutoff. If there is no **Fleet message alarms** section, follow the stopping condition printed in the order row.

For Morrow at 30% water and 14 °C with its saved capacity, the timed first stage gives **174989518 seconds** and an estimated **28 November 2253**. The checkpoint is about **29.9006%** coverage and **0.00502777 atm** vapour. A different rate, turn length or start date can move the reminder. Use the values in your current forecast.

## Work through Morrow’s three orders

Choose **Try an example**. The starting Morrow forecast uses **CC 0**, automatic water, no ideal temperature, **Whole orbit (highest colony cost)** and **Fastest**. It takes **2.641 years**. Its sequence is Add Water Vapour, Add Oxygen and Wait for water settling. It reaches about 20.001% water. Prairie and Steppe qualify.

### Give Morrow a warmer, wetter endpoint

Set **Target water coverage (%)** to **30** and **Ideal final temperature (°C)** to **14**. Keep the other defaults, leave both facility count and turn length blank, and leave alarms off. Choose **Calculate plan**. The operating colony is Tern Anchorage. The example starts on 12 May 2248 and uses 30-day turns.

| Step | Add this gas | Maximum Atm | Estimated end date |
| --- | --- | --- | --- |
| 1 | Water Vapour | 0.00684 | 13 December 2253 |
| 2 | Oxygen | 0.1 | 9 June 2255 |
| 3 | Aestusium | 0.04102135 | 27 February 2256 |

Step 1 stops at about **29.9195%** Hydro Extent with **0.00684681 atm** of vapour. The extra digits in that forecast reading describe what the full construction dose produced. Enter the **0.00684** cutoff printed in the row. Subsequent changes bring the final water coverage to **30.0913%**.

![The three orders from the 30% Morrow run. Read the cutoff and checkpoint together.](figures/orders.png)

The **Water first** route takes **7.798 game years** at about **0.0570462 atm/year**. It reaches **CC 0** and about **13.924 °C** at the midpoint. Continue to **Final terrain (optional)** to see which landscapes qualify there. If your values differ, check alarms, orbital basis, facility total, turn length and atmosphere preference against this setup.

## Choose a final terrain

After calculating, scroll to **Final terrain (optional)**. The planner takes the terrain family from the body’s saved dominant terrain, reads the campaign’s terrain catalogue and filters it against the environment the forecast **actually achieves**. This also applies to a **Closest modelled plan** with a usable endpoint. You can follow the gas orders without choosing a terrain.

1. Choose **Terrain type** on the left. The card shows the saved terrain, an alphabetical list of eligible types and a short description of your selection. Choosing one opens its guidance alongside the selector. It does not issue an order or change the forecast.
2. Read **Environmental settings for** the chosen terrain. It shows which water and temperature values produced this run, including when to leave a field blank, and the achieved readings. If it offers an **Alternative water target**, that value could narrow the competing terrains at the same temperature and gas mix. Enter it under **Planning targets** and select **Calculate plan**. Check climate and colony cost again. A terrain selection survives recalculation only while it still qualifies.
3. Read **Conditions to check in Aurora**. Compare **Required** with **Forecast** for water, temperature and, where relevant, seasonal temperature swing, oxygen partial pressure, total atmospheric pressure and a named gas in its atmospheric or frozen phase. Terrain oxygen requirements apply even when the planning species breathes a different gas. The terrain catalogue’s temperature scale reads 0.15 °C higher than the planner’s climate scale.
4. Read **Fixed geology** and the whole-orbit note. The family and tectonic activity belong to the body. A terrain that fits at the planning position can miss a year-round temperature limit.
5. Under **Gas orders in Aurora**, numbered links jump to the relevant gas steps. Use **complete order sequence** to see all preceding, intervening and settling steps. The card explains when the present environment already meets the terrain conditions.

### Check the outcome in game

**When the terrain can change** explains whether the current terrain still qualifies, what threshold the project crosses and what else could be drawn. Aurora 3.3 ordinarily keeps an eligible current terrain. In 3.3.1 a gas update that adds a year-round candidate can trigger another draw when the ordinary refresh keeps a non-base terrain. Aurora can draw the same terrain again. Removing competitors alone does not trigger the extra draw. Check **Economics → Environment → Dominant Terrain** after the update. [Aurora developer’s terrain rules](https://aurora4x.com/t/aurora-v3-3-1-patch-notes-november-14th-2026/1386)

## Narrow the terrain choices on Morrow

Return to the **30% water / 14 °C** example with saved capacity, CC 0 and alarms off. Choose **Temperate Forest**. Prairie and Steppe also qualify. The example catalogue requires **30–80%** water for the forest, a catalogue temperature of **5–30 °C** and at least **0.09 atm** of oxygen. Your own campaign supplies its own terrain definitions.

![The forest guidance shows the inputs for this run, what they achieved and an alternative water target.](figures/terrain-settings.png)

| Change to the Morrow example | What to look for after recalculating |
| --- | --- |
| Keep **30%** water and **14 °C** | Final coverage is **30.0913%**, oxygen is **0.1 atm** and the terrain check reads about **14.0735 °C** on Aurora’s scale. All three terrain names remain available. |
| Set water to **62.5%** and keep **14 °C** | The forecast takes **22.014 years** and achieves **62.4271%** coverage and CC 0. Temperate Forest is the only qualifying type in this example. Compare the new orders and the longer commitment with the 30% run. |
| Return water to **30%** and set **70 °C** | The result changes to **Closest modelled plan**. The model reaches about **14.007 °C** and **29.9556%** water. Prairie and Steppe qualify. The forest’s 30% minimum applies to the achieved water level, even though the planning target says 30%. |

If **Terrain unavailable** appears, read **Next step** on the card. A water-only mismatch may name the nearest terrain and a compatible water range. Other messages distinguish missing family, catalogue, gas-phase, orbital or tectonic data from an unsuitable body. Adjust a target for a climate mismatch. Refresh or choose a different save for missing records. Choose a different body for incompatible geology, a gas giant or gravity below 0.1 g.

In modern catalogues, the airless boundary is **0.005 atm**. Below it, a qualifying base terrain can also appear. Older catalogues use a **Legacy base-terrain rule** at zero pressure, above 10 atm, or where a checked temperature is below −150 °C or above 200 °C. The card identifies the rule that applies to your save.

## Refresh a forecast and resolve problems

After Aurora advances or your colony changes, **save in Aurora first**, then choose **Refresh from save**. The planner rereads the selected database, campaign and civilisation. It retains the body and inputs where available, and recalculates a previously current forecast. If inputs were edited, choose **Calculate plan**. A failed read leaves the last successful snapshot available. Check the game date before using it.

Use **Change save** to choose another database, or select the same file to change campaign or civilisation. A different campaign resets the targets and alarms. The example has **Open Aurora save** in place of **Change save** and has no refresh button.

| What you see | What to do |
| --- | --- |
| The app does not open, or the guide link fails | Extract the whole ZIP, keep its folders together and launch the executable from the extracted folder. The app needs an installed Edge or Chrome. The PDF also opens directly from that folder. |
| Busy or unreadable database, empty campaign list, or no selectable civilisation | Let Aurora finish saving. Choose its actual readable **AuroraDB.db**. Check both dropdowns for a campaign with a player-controlled civilisation. **Try again** retries a failed world-data load. |
| An old order, missing workforce detail or an unexpected system list | Check the selected campaign, civilisation and saved date. Save and refresh. Recheck the star filter and selected body. |
| Zero output or no completion date | Inspect the operating colony, workforce and ship assignments. For future capacity, model a positive facility total. For an unusable water cutoff, enable fleet alarms and recalculate. These address different causes. |
| A target or orbital basis is unavailable | Read the reason in the forecast and its assumptions. Check the input ranges, atmosphere or survey data, and compare a Whole orbit run. Gas giants, excessive gravity and fixed uninhabitable bodies can rule out settlement. |
| Saved and calculated CC differ, or a stage ends early/late | The save’s CC can reflect the preceding update. Compare current game readings, recent construction timing and the selected colony’s effective output. Refresh and recalculate from the new starting point. |
| Terrain selector or alarm-copy control is grey | Complete the required fields, wait for calculation, then recalculate changed inputs. If the terrain is still unavailable, follow its specific **Next step**. |
