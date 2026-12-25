// Industrial monitoring, English. A page says when a reading was taken and never that something is happening now. What is not
// measured is said to be not measured. Refusals of the service are in en.js (workspace.errors).
export default {
  view: { site: 'Facility', meter: 'Meter', devices: 'Devices', incidents: 'Incidents', incidentsCount: 'Incidents ({{count}})', compare: 'Comparisons' }, views: 'Views of industrial monitoring',
  notice: 'These pages show what meters counted. They change no reading, no record in the ledger and no machine, and they send no message to anybody.',
  simulated: 'Simulated', simulatedNote: 'This factory was invented for the demonstration. Its readings were calculated by a program, not measured. They were loaded once, so its gateway is reported silent after some time. They never enter the ledger.',
  facility: 'Facility', noFacility: 'No facility is registered yet. Add one under Organization & Facilities.', period: 'Period', today: 'Today', lastDays: 'Last {{count}} days', ownDays: 'Own dates', from: 'First day', to: 'Last day',
  tooLong: 'Choose at most {{days}} days.', notADay: 'Choose a first and a last day.', askedAt: 'Asked the service at {{at}}. It is asked again every minute.', clocks: 'Times on the clocks of {{zone}}',
  yes: 'Yes', no: 'No', minutes: '{{count}} min', openIncidents_one: '{{count}} open incident', openIncidents_other: '{{count}} open incidents',
  empty: {
    title: 'No meter is registered for this facility', body: 'A meter is written down first, then a second person approves how it is set up. Only then are its readings accepted.',
    simulation: 'For the demonstration, an invented factory can be loaded: seven simulated meters with 28 days of calculated readings. Four faults were planted in them, so that you can see how they are found.',
    load: 'Load the simulated factory', register: 'Register devices', readOnly: 'Your role can read. Loading or registering needs a person who may enter data.',
  },
  contact: { HEARD: 'Heard recently', SILENT: 'Silent', NEVER_HEARD: 'Never heard', NO_SETTING: 'Not set up', NO_POINTS: 'No meter behind it', NOT_IN_SERVICE: 'Not in service' },
  device: { REGISTERED: 'Registered only', IN_SERVICE: 'May send', PAUSED: 'Paused', REMOVED: 'Removed' },
  decision: { WAITING: 'Waiting for a decision', APPROVED: 'Approved', REJECTED: 'Rejected' },
  incident: {
    DETECTED: 'New', OPEN: 'Seen', INVESTIGATING: 'Being looked into', RESOLVED: 'Resolved', DISMISSED: 'Dismissed',
    seen: 'What was seen', detected: 'Found by the check', due: 'Look at it before', around: 'The readings around it', openMeter: 'Open the meter for these days', next: 'What to look at', noMachine: 'This page cannot switch a machine. Decide at the machine and follow its safety rules.',
    closed: 'How it ended', outcome: 'What it was', by: 'Closed by', version: 'Rules: {{version}}',
  },
  quality: { VALID: 'Good and calibrated', NOT_CALIBRATED: 'Plausible, no certificate', SUSPECT: 'In question, not used', INVALID: 'Impossible, not used' },
  verdict: { AGREES: 'Agrees', DIFFERS: 'Differs', NO_JUDGEMENT: 'No judgement', NOT_COMPARABLE: 'Not comparable', PARTS_EXCEED_WHOLE: 'The parts are more than the whole', REST_NOT_MEASURED_SEPARATELY: 'Fits, with a rest' },
  verdictWhy: { NOT_ENOUGH_MEASURED: 'The readings cover less than 99 % of the period.', UNCERTAINTY_NOT_KNOWN: 'The accuracy of the meter or of the supplier’s meter is not known.', METER_NOT_CALIBRATED: 'The meter has no valid certificate for these days.' },
  why: { GAP: 'no reading', NO_SETTING: 'the meter was not set up', COUNTER_FELL: 'the counter went backwards', MORE_THAN_POSSIBLE: 'more than the connection can carry', PASSED_ITS_END: 'the counter passed its end' },
  kind: { electricity_energy: 'Electricity', electricity_reactive: 'Reactive electricity', gas_volume: 'Gas', water_volume: 'Water', fuel_volume: 'Fuel', active_power: 'Electric power', voltage: 'Voltage', current: 'Current', temperature: 'Temperature', humidity: 'Humidity', pressure: 'Pressure', machine_state: 'State of a machine' },
  machine: { 0: 'Off', 1: 'Running', 2: 'Fault', UNKNOWN: 'Not known' },
  site: {
    figures: 'Figures of the period', counted: '{{name}}, counted', peak: 'Highest quarter-hour', peakUnsure_one: '{{count}} quarter-hour was not fully measured. It could have been higher.', peakUnsure_other: '{{count}} quarter-hours were not fully measured. One of them could have been higher.',
    nothing: 'Not measured', complete: 'Covers the whole period.', measured: 'Covers {{share}} % of the period. The rest is not filled in.', heard: 'Meters heard recently', lastMessage: '{{name}}: last message {{at}}', lastReading: 'Last reading {{at}}', noReading: 'No reading yet',
    strips: 'All meters at the same instant', stripsNote: 'Each curve has its own scale. Move over a curve or use the slider to read every meter at one instant.', instant: 'Instant', noInstant: 'Choose with the slider', upTo: 'up to {{value}} {{unit}}', stateOnly: 'Shows states, not amounts. Open the meter to see how long each lasted.', more: 'Show {{count}} more', toIncidents: 'What needs a look',
  },
  flow: {
    title: 'Where it went', note: 'The meters stand behind each other as approved. What the meter in front counted and none behind it did is shown as its own part.', rest: 'Not measured separately', measured: 'covers {{share}} % of the period', nothing: '{{name}} counted nothing in this period.',
    NOT_COMPARABLE: 'One of these meters covers less than 99 % of the period. No rest is stated.', PARTS_EXCEED_WHOLE: 'The meters behind counted more than the one in front. Check the wiring, the transformer ratios and the clocks.',
  },
  chart: {
    mean: 'Mean of each step', gap: 'Not measured', notUsed: 'Readings not used', look: 'Worth a look', nothing: 'There is nothing to draw for this period.', notMeasured: 'Not measured', partly: 'Only {{share}} % of the step was measured', say: '{{time}}: {{value}} {{unit}}', sayGap: '{{time}}: not measured ({{why}})',
    table: 'The same figures as a table', from: 'From', to: 'To', keys: 'The arrow keys read one step after another, Page Up and Page Down move by 24 steps.',
    sourceCounter: 'Calculated by the service from the counter, as the mean of each step. A counter goes on while readings are missing: the total includes hatched hours between two readings, only their course is not known.', sourceValue: 'Mean of the readings of each step, calculated by the service.', step: { quarter: 'One step is a quarter-hour.', hour: 'One step is an hour.', day: 'One step is a day.' }, openDay: 'Choose a step to open its day.',
  },
  heat: { title: 'At which hours', note: 'Each line is a day, each field an hour. Choose a day to open it. The table above has the same figures.' },
  meter: { choose: 'Meter', behind: 'behind “{{name}}”', counted: 'Counted', average: 'Mean', measured: 'Time measured', covered: 'Covered by the counter', gapsStay: 'The rest is not filled with an estimate.' },
  qualityPart: {
    title: 'How far these readings can be used', note: 'Every reading is kept as it came. Rules that people entered for this meter sort them.', states: 'Readings by quality', count_one: '{{count}} reading', count_other: '{{count}} readings', simulated: 'A simulated meter can never be calibrated.', calibrated: 'Only calibrated readings can be proposed for the ledger.',
    readings: 'See the readings', none: 'The rules found nothing in this period.', found: 'What the rules found', look: 'See the day', lookAt: 'See the day: {{what}}, {{at}}', experimental: 'Experimental rule. In our test it missed its limits in seven of nine cases.', notJudged: 'Not checked, because nobody entered the limit: {{rules}}.',
  },
  finding: {
    MISSING: 'No reading', IMPOSSIBLE: 'Impossible value', STUCK: 'The same value for too long', JUMP: 'Sudden jump', LATE: 'Arrived late', COUNTER_FELL: 'Counter went backwards', MORE_THAN_POSSIBLE: 'More than possible', PASSED_ITS_END: 'Counter passed its end', NOT_CALIBRATED: 'Not calibrated',
    LIMIT: 'Limit crossed', AFTER_HOURS: 'Use outside working hours', UNUSUAL: 'Unusual for this hour',
  },
  setup: {
    title: 'How this meter is set up', note: 'A setting counts from its date, after a second person approved it. Earlier days keep the setting of their time.', propose: 'Propose a change', none: 'Nothing is set up yet. Readings of this meter are refused until a setting is approved.', version: 'Version {{version}}', since: 'from {{at}}',
    device: 'Device', above: 'Stands behind', supply: 'The connection to the supplier', reason: 'Reason', toDevices: 'To the devices',
  },
  content: {
    every_s: 'One reading every', ratio: 'Transformer ratio', transformer_pct: 'Accuracy of the transformer', digits: 'Digits of the counter', most: 'Highest possible', least: 'Lowest possible', step: 'Largest change', stuck_after_s: 'Same value is a fault after', stuck_min: 'Same value is a fault after',
    high: 'Upper limit', low: 'Lower limit', idle: 'Usual at rest', unusual: 'Look for unusual hours (experimental)', days_off: 'Days off', opens: 'Work begins (hour)', closes: 'Work ends (hour)', holidays: 'Holidays', meter_ref: 'Meter number on the bill',
  },
  contentHint: {
    ratio: 'As on the plate. Empty: 1.', transformer_pct: '95 %, from its certificate.', digits: 'Before the decimal point.', most: 'What the connection can carry.', least: 'What the sensor can show.', step: 'For one minute.', stuck_min: 'Empty: not checked.', high: 'Reported when an hour lies above.', low: 'Reported when an hour lies below.', idle: 'Reported when more is used outside working hours.',
    meter_ref: 'Exactly as printed. It joins the meter to its bills.', unusual: 'Compares each hour with the six weeks before. In our test the rule missed its limits in seven of nine cases. It never opens an incident.',
  },
  weekday: { 0: 'Monday', 1: 'Tuesday', 2: 'Wednesday', 3: 'Thursday', 4: 'Friday', 5: 'Saturday', 6: 'Sunday' },
  table: '{{what}}: table',
  readings: { title: 'The readings themselves', asSent: 'As they were sent', note: 'These digits are the evidence. They cannot be changed or deleted here.', none: 'No reading was received for this time.', time: 'Time at the meter', state: 'What became of it', batch: 'Message {{batch}}', signed: 'signed', next: 'The next 200' },
  devices: {
    blockedTitle: 'Real devices are not released yet.', blocked: 'You can write them down to plan. They get no key and cannot send until the owner of the platform opens that step.', registered: '“{{name}}” is registered. A second person has to put it into service.', pointRegistered: '“{{name}}” is registered. Now propose how it is set up.',
    gateways: 'Gateways', gatewaysNote: 'A gateway collects the meters behind it and sends their readings. Its state is read from its messages.', noGateway: 'No gateway is registered.', meters: 'Meters', metersNote: 'A device can be exchanged. The measuring point and its history stay.', noMeter: 'No meter is registered.',
    permission: 'Permission', last: 'Last message', never: 'None yet', clock: 'Its clock', clockUnknown: 'Too few messages to say', clockRight: 'Right within {{seconds}} s', clockWrong: 'Wrong by {{seconds}} s', day: 'Last 24 hours', dayCounts: '{{stored}} readings kept, {{refused}} refused, {{repeated}} sent again', key: 'Key', keyEnds: 'valid until {{at}}', noKey: 'No valid key',
    measures: 'Measures', nothingYet: 'Nothing yet', lastReading: 'Last reading', contact: 'State', one: 'Device', facts: 'Facts', enteredBy: 'Entered by', stateBy: 'Last changed by', otherStarts: 'Somebody other than the person who entered it has to put it into service.',
  },
  move: { IN_SERVICE: 'Let it send', PAUSED: 'Pause', REMOVED: 'Remove for good' },
  role: { GATEWAY: 'Gateway', METER: 'Meter' }, origin: { SIMULATED: 'Simulated', PHYSICAL: 'Real (planning only)' },
  keys: {
    title: 'Keys', note: 'A gateway shows its key with every message. The platform keeps only a fingerprint of it.', none: 'No key was made.', once: 'Copy this key now. It is shown only once.', hide: 'I have copied it', revoked: 'The key is revoked. Messages with it are refused.', revokedAt: 'revoked {{at}}', ended: 'ended', revoke: 'Revoke',
    reason: 'Reason for revoking', days: 'Valid for (days)', create: 'Make a key', admin: 'Only an administrator makes or revokes keys.',
  },
  calibration: {
    title: 'Calibration', simulated: 'Nobody can calibrate a device that does not exist.', none: 'No certificate is entered. Its readings count as not calibrated.', line: 'Certificate {{number}}, {{laboratory}}, {{dates}}', pct: 'Accuracy ±{{value}} % (95 %)', pctUnknown: 'The certificate states no accuracy for the whole range.', add: 'Enter a certificate',
    on: 'Calibrated on', until: 'Valid until', laboratory: 'Laboratory', number: 'Certificate number', uncertainty: 'Accuracy in % (95 %)', uncertaintyHint: 'Only if the certificate states it.', document: 'Document of the certificate',
  },
  form: {
    cancel: 'Cancel', choose: 'Choose', registerDevice: 'Register a device', registerPoint: 'Register a measuring point', propose: 'Send for approval', role: 'Kind of device', origin: 'Real or simulated', originHint: 'This can never be changed later.', gateway: 'Gateway', noGateway: 'None', name: 'Name', maker: 'Maker', model: 'Model', serial: 'Serial number', firmware: 'Firmware',
    code: 'Code', codeHint: 'The gateway uses it. Letters, digits, dot, hyphen, underscore.', pointName: 'What is measured there', kind: 'What it measures', unit: 'Unit of the meter', unitHint: 'Readings in another unit are refused.', every: 'One reading every (minutes)', validFrom: 'Valid from', limits: 'What should be reported',
    settingNote: 'Leave empty what you do not know. A rule without its limit is not applied, and the page says so.', calibrationNote: 'Load the certificate under Bills & Evidence first. It has to be approved before this entry can be.',
  },
  decide: { own: 'You prepared this. Another person decides.', comment: 'Why', approve: 'Approve', reject: 'Reject' },
  severity: { high: 'High', medium: 'Medium', low: 'Low' },
  rule: {
    GATEWAY_SILENT: 'A gateway is silent', POINT_SILENT: 'A meter is silent', BATCH_CHANGED: 'A message came again with other content', SIGNATURE_REFUSED: 'A signature did not fit', CLOCK_WRONG: 'The clock of a gateway is wrong', READINGS_REFUSED: 'Readings were refused', IMPOSSIBLE: 'Impossible values', COUNTER_FELL: 'A counter went backwards',
    MORE_THAN_POSSIBLE: 'More than the connection can carry', STUCK: 'The same value for too long', JUMP: 'Sudden jumps', LIMIT: 'A limit was crossed', AFTER_HOURS: 'Use outside working hours', PARTS_EXCEED_WHOLE: 'The parts are more than the whole', DIFFERS_FROM_BILL: 'Meter and bill differ', CALIBRATION_ENDS: 'A calibration ends', KEY_ENDS: 'A key ends',
  },
  ruleWhy: {
    GATEWAY_SILENT: 'No message came for more than four times the usual distance. Nothing is known about the meters behind it since then.', POINT_SILENT: 'Its gateway sends, but this meter has been missing for more than four times the usual distance.', BATCH_CHANGED: 'A gateway sent a message with a number it had used before, but with other readings. The first one was kept.', SIGNATURE_REFUSED: 'A message had a valid key, but its signature did not fit its content. It was refused.',
    CLOCK_WRONG: 'The gateway’s clock and ours differ by more than two minutes. Its readings stand at the wrong time.', READINGS_REFUSED: 'Single readings could not be accepted, for example in another unit or from a point that is not set up. The others of the message were kept.', IMPOSSIBLE: 'Values lie outside what is physically possible for this meter. They are kept as evidence and not used in any figure.',
    COUNTER_FELL: 'A counter only goes up. After a lower value, the amount in between is not known.', MORE_THAN_POSSIBLE: 'Between two readings, the counter rose by more than this connection can carry.', STUCK: 'The value did not change at all for longer than was entered as a fault. It is left out of the figures.', JUMP: 'The value changed faster than was entered as possible.', LIMIT: 'At least one hour lies beyond the limit that a person entered.',
    AFTER_HOURS: 'Outside the working hours more was used than was entered as usual at rest.', PARTS_EXCEED_WHOLE: 'The meters behind this one counted more than it did. That cannot be, if the wiring is as approved.', DIFFERS_FROM_BILL: 'The difference is larger than the accuracy of both and the time not measured allow. Neither is taken as right.', CALIBRATION_ENDS: 'The certificate ends within 30 days or has ended. Later readings count as not calibrated.', KEY_ENDS: 'The last valid key of this gateway ends within 14 days. After that its messages are refused.',
  },
  ruleNext: {
    GATEWAY_SILENT: 'Check its power, its network and its key. A gateway that keeps its readings sends them later.', POINT_SILENT: 'Check the cable between meter and gateway and the display of the meter.', BATCH_CHANGED: 'Look at the software of the gateway. If nobody can explain it, revoke its key.', SIGNATURE_REFUSED: 'Find out who sent it. If it was not the gateway, revoke its key.', CLOCK_WRONG: 'Set the clock of the gateway and let it follow a time server.',
    READINGS_REFUSED: 'Compare the units and codes in the gateway with the register.', IMPOSSIBLE: 'Compare the display of the meter with the reading, then check the cable and the settings.', COUNTER_FELL: 'Was the meter exchanged or reset? Then enter the change with its date.', MORE_THAN_POSSIBLE: 'Check the transformer ratio and the number of digits.', STUCK: 'Compare the sensor with a second one in the same place.', JUMP: 'Check the contact of the sensor.',
    LIMIT: 'Ask on site what ran in these hours.', AFTER_HOURS: 'Ask what ran in these hours. Work at an unusual time is a good explanation: record it.', PARTS_EXCEED_WHOLE: 'Compare the wiring on site with the approved one, and the clocks and ratios of the meters.', DIFFERS_FROM_BILL: 'Compare the meter number, the days and the reading on the bill. Ask the supplier if they fit.', CALIBRATION_ENDS: 'Order the next calibration.', KEY_ENDS: 'Make a second key, put it into the gateway, then revoke the old one.',
  },
  outcome: { DEFECT_CONFIRMED: 'A defect was confirmed', DATA_FAULT: 'The data were wrong', EXPECTED: 'Expected and explained', NOT_EXPLAINED: 'Could not be explained' },
  incidents: {
    intro: 'The rules look at the last seven days when somebody asks for it. No schedule runs and nobody is notified outside this page. An incident is a question, not proof of a defect.', check: 'Check the last seven days', done: 'Checked. New: {{found}}, still going on: {{continued}}.', show: 'Show', onlyOpen: 'Open incidents', all: 'All incidents', subject: 'Meter or gateway', every: 'All',
    none: 'No incident is recorded for this choice.', noneYet: 'No incident is recorded for this choice. Start the check to look at the last seven days.', list: 'Incidents', line: 'When they were seen', severity: 'Importance', what: 'What', first: 'First seen', last: 'Last seen', state: 'State', overdue: 'Waiting too long', showing: '{{shown}} of {{total}} shown', openOne: 'Open: {{rule}}, {{name}}', one: 'Incident',
    outcomes: 'How closed incidents ended', outcomesNote: 'As recorded by the people who closed them. Too few to judge a rule by.',
  },
  detail: {
    offset_s: 'Difference of the clocks', seconds: '{{count}} s', expected_within_s: 'Expected within', last_message_at: 'Last message', last_reading_at: 'Last reading', ends_at: 'Ends', valid_until: 'Certificate until', amount: 'Counted in front', rest: 'Rest', meter: 'Meter', bill: 'Bill', difference_pct: 'Difference', record_id: 'Record', openRecord: 'Open the records of the facility', times: 'When', more: 'and {{count}} more',
  },
  act: {
    title: 'What you can do', readOnly: 'Your role can read incidents.', note: 'Note', noteHint: 'What you saw or did. It is needed to comment and to close.', outcome: 'What it was', outcomeHint: 'Needed to close it.', document: 'Document as evidence', noDocument: 'None', comment: 'Add the note', acknowledge: 'I have seen it', investigate: 'I am looking into it', resolve: 'Resolve', dismiss: 'Dismiss', reopen: 'Open again',
    other: 'A person who set up this meter cannot close an incident about it.', saved: 'Saved.',
  },
  history: { title: 'What happened', none: 'Nothing yet.' },
  subject: { DEVICE: 'Device', KEY: 'Key', POINT: 'Measuring point', SETTING: 'Setting', CALIBRATION: 'Calibration', INCIDENT: 'Incident', BATCH: 'Message' },
  did: { REGISTERED: 'registered', IN_SERVICE: 'may send', PAUSED: 'paused', REMOVED: 'removed', CREATED: 'made', REVOKED: 'revoked', PROPOSED: 'proposed', APPROVED: 'approved', REJECTED: 'rejected', DETECTED: 'found', OPEN: 'seen or opened again', INVESTIGATING: 'being looked into', RESOLVED: 'resolved', DISMISSED: 'dismissed', COMMENTED: 'note added', BATCH_CHANGED: 'sent again with other content', SIGNATURE_MALFORMED: 'signature not readable', SIGNATURE_UNKNOWN_KEY: 'signed with an unknown key', SIGNATURE_BAD_SIGNATURE: 'signature did not fit', SIGNATURE_OUTSIDE_TIME_WINDOW: 'signature too old or too new', SIGNATURE_REPLAYED: 'signature used a second time' },
  compare: {
    balance: 'The meters behind a meter', balanceNote: 'The rest is what the meter in front counted and none behind it did. It is stated only if every meter covers at least 99 % of the period.', noTree: 'No approved setting puts a meter behind another one.', meter: 'Meter', notKnown: 'Not stated', result: 'Result', changed: 'The wiring of these meters changed in the period, so they are left out: {{codes}}.',
    bills: 'Meter and bill', billsNote: 'Approved records from bills beside the supply meter with the same number. The bill stays the source. A judgement needs the accuracy of both.', noBills: 'No approved bill carries the number of one of these meters. Enter the number from the bill in the setting of the supply meter.', number: 'Number {{number}}', meterSays: 'Meter', billSays: 'Bill', difference: 'Difference',
    ledger: 'From a meter to the ledger', ledgerNote: 'No reading becomes a record by itself. A calibrated real meter can prepare a draft for days that no bill covers, and that draft is approved like any other. A meter that stands behind another one is refused, because its energy is already counted. Simulated meters are always refused. As long as real devices are not released, no draft can come from a meter.',
  },
};
