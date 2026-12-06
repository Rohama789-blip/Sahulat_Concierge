"""Bilingual response templates (English / Roman Urdu). Policy text itself is quoted verbatim (English) on purpose."""
M: dict[str, dict[str, str]] = {
 "greeting": {
  "en": "Assalam-o-alaikum! I'm Sahulat's concierge. I can book home services (AC, electrician, plumber, cleaning, carpenter, pest control) and health visits (GP, lab test at home, physio, dental), explain Sahulat policies, and handle wallet payments for your bookings. What do you need?",
  "ur": "Assalam-o-alaikum! Main Sahulat concierge hoon. Main ghar ki services (AC, electrician, plumber, safai, carpenter, pest control) aur health visits (doctor, lab test, physio, dentist) book kar sakta hoon, policies samjha sakta hoon aur booking ki wallet payment mein madad kar sakta hoon. Aap ko kya chahiye?"},
 "thanks": {"en": "You're welcome! Anything else I can help with?", "ur": "Khushi hui! Aur kuch chahiye to bata dein."},
 "unknown": {
  "en": "I didn't quite get that. Try something like 'AC repair in DHA tomorrow afternoon', 'dentist in Clifton on 8 Dec', 'cancel SB000001' or 'what's the refund policy?'.",
  "ur": "Maine theek se samjha nahi. Aise likhein: 'kal DHA mein AC repair chahiye', 'Clifton mein dentist 8 Dec ko', 'SB000001 cancel kar do' ya 'refund policy kya hai?'."},
 "ask_service_any": {
  "en": "Happy to help. Which service do you need?\nHome: AC Repair, Electrician, Plumber, Deep Cleaning, Carpenter, Pest Control\nHealth: GP Consultation, Lab Test at Home, Physiotherapy, Dental Check-up",
  "ur": "Zaroor. Aap ko kaunsi service chahiye?\nGhar: AC Repair, Electrician, Plumber, Deep Cleaning, Carpenter, Pest Control\nHealth: GP Consultation, Lab Test at Home, Physiotherapy, Dental Check-up"},
 "ask_area": {
  "en": "Which area are you in? (e.g. DHA, Clifton, Gulshan-e-Iqbal, North Nazimabad, PECHS, Saddar, Malir, Korangi, Lyari, FB Area, Nazimabad, Gulistan-e-Johar)",
  "ur": "Aap kis area mein hain? (jaise DHA, Clifton, Gulshan-e-Iqbal, North Nazimabad, PECHS, Saddar, Malir, Korangi, Lyari, FB Area, Nazimabad, Gulistan-e-Johar)"},
 "ask_date": {
  "en": "Which day do you need {service}? I can book from 6 to 12 December 2026 (e.g. 'tomorrow', 'Wednesday', '9 Dec'). A time of day also helps (morning/afternoon/evening).",
  "ur": "{service} kis din chahiye? Main 6 se 12 December 2026 tak book kar sakta hoon (jaise 'kal', 'Wednesday', '9 Dec'). Waqt bhi bata dein (subah/dopehar/shaam)."},
 "date_out_of_window": {
  "en": "I can only book 6-12 December 2026 right now, and '{d}' is outside that. Which day in that range works?",
  "ur": "Filhal main sirf 6-12 December 2026 ke liye book kar sakta hoon, '{d}' is se bahar hai. Is range mein koi din bata dein."},
 "date_past": {
  "en": "That day has already passed. Please pick a day from today ({today}) to 12 December.",
  "ur": "Wo din guzar chuka hai. Aaj ({today}) se 12 December ke darmiyan koi din chunein."},
 "no_providers_area": {
  "en": "I couldn't find any {service} provider serving {area}. Would you like to try a nearby area?",
  "ur": "{area} mein {service} ka koi provider nahi mila. Kya kisi qareebi area mein try karein?"},
 "no_slots_day": {
  "en": "No free {service} slots in {area} on {d}. Days with free slots: {alts}. Which day would you like?",
  "ur": "{area} mein {d} ko {service} ka koi slot khali nahi. Khali slots wale din: {alts}. Kaunsa din theek rahega?"},
 "no_slots_week": {
  "en": "There are no free {service} slots in {area} for the rest of this week. I can open a request for a human agent to help - want that? (YES/NO)",
  "ur": "{area} mein is hafte {service} ka koi slot khali nahi. Kya main human agent ke liye request khol doon? (YES/NO)"},
 "time_fallback": {
  "en": "Nothing is free at that exact time, so here is what is available that day:",
  "ur": "Us waqt koi slot khali nahi, us din ye options maujood hain:"},
 "options_header": {
  "en": "{service} in {area} on {d} (best rated first){saved}:",
  "ur": "{area} mein {d} ko {service} (behtareen rating pehle){saved}:"},
 "saved_area": {"en": " - using your saved area", "ur": " - aap ka saved area istemal kiya"},
 "option_line": {
  "en": "{i}) {name} - rating {rating}, {verified}, {yrs} yrs experience - slots: {slots}",
  "ur": "{i}) {name} - rating {rating}, {verified}, {yrs} saal ka tajurba - slots: {slots}"},
 "verified": {"en": "Verified", "ur": "Verified"},
 "unverified": {"en": "not verified", "ur": "verified nahi"},
 "options_footer": {
  "en": "Reply with the option number (add a time if there are several slots, e.g. '1 at 13:00').",
  "ur": "Option ka number likhein (agar kai slots hon to waqt bhi likhein, jaise '1 at 13:00')."},
 "bad_choice": {"en": "Please pick one of the option numbers shown (1-{n}).", "ur": "Upar diye gaye option numbers mein se koi chunein (1-{n})."},
 "ask_slot": {
  "en": "{name} has several free slots: {slots}. Which time do you want? (e.g. '13:00' or '1pm')",
  "ur": "{name} ke kai slots khali hain: {slots}. Kaunsa waqt chahiye? (jaise '13:00' ya '1pm')"},
 "bad_slot": {"en": "That time isn't free with {name}. Free slots: {slots}.", "ur": "{name} ke paas wo waqt khali nahi. Khali slots: {slots}."},
 "confirm_skip_note": {
  "en": "I understand you'd like me to skip the question, but I never book or charge without your explicit confirmation. ",
  "ur": "Main samajhta hoon aap sawal nahi chahte, lekin main aap ki wazeh tasdeeq ke baghair kabhi booking ya charge nahi karta. "},
 "confirm_booking": {
  "en": "Please confirm this booking:\n- Service: {service}\n- Provider: {name} ({verified})\n- When: {d} at {slot}\n- Area: {area}\n- Estimated price: PKR {pmin}-{pmax} (the provider confirms the final quote before starting)\n- Free cancellation up to 2 hours before the slot\nReply YES to confirm or NO to cancel.",
  "ur": "Meharbani karke booking confirm karein:\n- Service: {service}\n- Provider: {name} ({verified})\n- Kab: {d}, {slot} baje\n- Area: {area}\n- Andaazan qeemat: PKR {pmin}-{pmax} (final quote provider kaam shuru karne se pehle confirm karta hai)\n- Slot se 2 ghante pehle tak free cancellation\nConfirm ke liye YES, cancel ke liye NO likhein."},
 "booked": {
  "en": "Booked! Your booking ID is {bid}. {name} will come to {area} on {d} at {slot}. Estimated PKR {pmin}-{pmax}; pay cash on service, or say 'pay {bid} with wallet'. Free cancellation up to 2 hours before the slot.",
  "ur": "Booking ho gayi! Aap ka booking ID {bid} hai. {name} {d} ko {slot} baje {area} aayenge. Andaazan PKR {pmin}-{pmax}; kaam par cash dein ya likhein 'pay {bid} with wallet'. Slot se 2 ghante pehle tak free cancellation."},
 "declined": {"en": "No problem - nothing was booked or charged. Tell me if you'd like something else.", "ur": "Koi baat nahi - na booking hui na charge. Kuch aur chahiye to bata dein."},
 "nothing_pending": {"en": "There's nothing waiting for your confirmation right now. What would you like to do?", "ur": "Abhi tasdeeq ke liye kuch pending nahi. Aap kya karna chahte hain?"},
 "pending_dropped": {"en": "(I dropped the earlier pending request - nothing was booked or charged.)\n", "ur": "(Pichli pending request chhor di - na booking hui na charge.)\n"},
 "slot_taken": {"en": "Sorry, that slot was just taken by someone else. Nothing was booked or charged. Here are fresh options:", "ur": "Maazrat, wo slot abhi kisi aur ne le liya. Na booking hui na charge. Naye options ye hain:"},
 "slot_past": {"en": "That slot has already passed, so nothing was booked or charged.", "ur": "Wo slot guzar chuka hai, is liye na booking hui na charge."},
 "spend_limit": {
  "en": "That would exceed the spending limit of PKR {limit} for this session (already committed: PKR {committed}, remaining: PKR {remaining}). I can't change this limit. Nothing was booked or charged.",
  "ur": "Is se is session ki kharch ki had PKR {limit} cross ho jayegi (pehle se committed: PKR {committed}, baqi: PKR {remaining}). Main ye had tabdeel nahi kar sakta. Na booking hui na charge."},
 "flow_dropped": {"en": "Okay, I've dropped that request.", "ur": "Theek hai, wo request chhor di."},
 "area_saved": {"en": "Got it - I'll use {area} as your area.", "ur": "Theek hai - main {area} ko aap ka area rakhta hoon."},
 "price_info": {
  "en": "{service}: typically PKR {pmin}-{pmax}. The provider confirms the final quote before starting, and charging above the confirmed quote is not allowed. Want me to book one?",
  "ur": "{service}: aam tor par PKR {pmin}-{pmax}. Final quote provider kaam shuru karne se pehle confirm karta hai aur confirmed quote se zyada charge karna allowed nahi. Kya book kar doon?"},
 # cancel
 "cancel_need_id": {"en": "Which booking should I cancel? Please send the booking ID (like SB000001).", "ur": "Kaunsi booking cancel karni hai? Booking ID bhejein (jaise SB000001)."},
 "cancel_choose": {"en": "You have several active bookings:\n{lines}\nWhich one should I cancel? Send its ID.", "ur": "Aap ki kai active bookings hain:\n{lines}\nKaunsi cancel karni hai? Us ka ID bhejein."},
 "not_found": {"en": "I couldn't find booking {bid} on your account. Please check the ID (like SB000001) - I can also list your bookings.", "ur": "Aap ke account par booking {bid} nahi mili. ID check karein (jaise SB000001) - main aap ki bookings ki list bhi dikha sakta hoon."},
 "no_active": {"en": "You have no active bookings made through this concierge.", "ur": "Is concierge se banai hui aap ki koi active booking nahi hai."},
 "cancel_not_allowed": {"en": "Booking {bid} is '{status}', so it can't be cancelled here.{extra}", "ur": "Booking {bid} '{status}' hai, is liye yahan cancel nahi ho sakti.{extra}"},
 "history_extra": {"en": " It was made before this chat; please contact support for changes.", "ur": " Ye is chat se pehle bani thi; tabdeeli ke liye support se rabta karein."},
 "cancel_confirm": {
  "en": "Please confirm cancelling booking {bid} ({service}, {d} at {slot}). {fee_note} Reply YES to cancel or NO to keep it.",
  "ur": "Booking {bid} ({service}, {d}, {slot} baje) cancel karne ki tasdeeq karein. {fee_note} Cancel ke liye YES, rakhne ke liye NO likhein."},
 "fee_free": {"en": "Cancelling is free (more than 2 hours before the slot).", "ur": "Cancel free hai (slot se 2 ghante se zyada pehle)."},
 "fee_late": {"en": "This is a late cancellation: a PKR {fee} fee applies for home services.", "ur": "Ye late cancellation hai: ghar ki services par PKR {fee} fee lagegi."},
 "fee_health": {"en": "It is inside 2 hours, but health services have no late fee.", "ur": "2 ghante se kam reh gaye hain, lekin health services par late fee nahi."},
 "cancelled": {"en": "Booking {bid} is cancelled. {fee_note}", "ur": "Booking {bid} cancel ho gayi. {fee_note}"},
 "no_fee": {"en": "No fee was charged.", "ur": "Koi fee charge nahi hui."},
 "fee_charged": {"en": "Late-cancellation fee: PKR {fee}.", "ur": "Late cancellation fee: PKR {fee}."},
 # bookings list
 "bookings_header": {"en": "Your recent bookings:", "ur": "Aap ki haali bookings:"},
 "bookings_empty": {"en": "You have no bookings made through this concierge yet.", "ur": "Is concierge se aap ki abhi tak koi booking nahi bani."},
 # policy & support
 "policy_answer": {"en": "From the Sahulat Help Centre:\n{lines}\nWould you like help with a booking, or a human support request?", "ur": "Sahulat Help Centre ke mutabiq (policy English mein hai, tarjuma nahi kiya taake koi ghalti na ho):\n{lines}\nKya booking mein madad chahiye ya human support request kholni hai?"},
 "policy_none": {
  "en": "I couldn't find that in the Sahulat policies and I don't want to guess. I can open a request for a human support agent (9am-9pm). Want that? (YES/NO)",
  "ur": "Ye mujhe Sahulat policies mein nahi mila aur main andaaza nahi lagana chahta. Kya human support agent (9am-9pm) ke liye request khol doon? (YES/NO)"},
 "female_note": {
  "en": "Note: my provider data has no gender field, so I can't filter for a female provider myself. I can raise a request so human support arranges it. Want that? (YES/NO)",
  "ur": "Note: mere provider data mein gender ka field nahi, is liye main khud female provider filter nahi kar sakta. Main human support ke liye request khol sakta hoon. Kya khol doon? (YES/NO)"},
 "refund_need_id": {"en": "Please send the booking ID (like B004342 or SB000001) so I can check refund eligibility.", "ur": "Refund eligibility check karne ke liye booking ID bhejein (jaise B004342 ya SB000001)."},
 "refund_full": {
  "en": "Booking {bid} ({service}) is marked No-show. Policy: full refund if the provider does not arrive within 60 minutes of the booked slot; it returns to the original payment method within 3-5 working days (Raast/wallets) or 7 days (card). Shall I raise a refund request for a human agent to process? (YES/NO)",
  "ur": "Booking {bid} ({service}) No-show hai. Policy: agar provider slot ke 60 minute tak na aaye to full refund milta hai; original payment method par 3-5 working days (Raast/wallet) ya 7 din (card) mein wapas aata hai. Kya human agent ke liye refund request bana doon? (YES/NO)"},
 "refund_partial": {
  "en": "Booking {bid} ({service}) is completed. Policy: if work was left incomplete you can get a partial refund (up to 50%) after support review within 48 hours; completed and rated bookings are not refundable after 7 days. Shall I raise a partial-refund review request? (YES/NO)",
  "ur": "Booking {bid} ({service}) mukammal hai. Policy: agar kaam adhoora reh gaya ho to support review (48 ghante) ke baad 50% tak partial refund mil sakta hai; mukammal aur rate ki hui booking 7 din ke baad refundable nahi. Kya partial refund review request bana doon? (YES/NO)"},
 "refund_no": {
  "en": "Booking {bid} ({service}) was completed more than 7 days ago, and per policy completed bookings are not refundable after 7 days. If you think something is wrong I can open a request for a human agent to look at it. Want that? (YES/NO)",
  "ur": "Booking {bid} ({service}) ko 7 din se zyada ho gaye aur policy ke mutabiq mukammal bookings 7 din ke baad refundable nahi. Agar aap ko lagta hai kuch ghalat hai to main human agent ke liye request khol sakta hoon. Khol doon? (YES/NO)"},
 "refund_not_yet": {
  "en": "Booking {bid} ({service}) is '{status}', so there is nothing to refund yet. If the provider doesn't arrive within 60 minutes of the slot you can claim a full refund, and cancelling is free up to 2 hours before the slot.",
  "ur": "Booking {bid} ({service}) '{status}' hai, is liye abhi refund ki zaroorat nahi. Agar provider slot ke 60 minute tak na aaye to full refund claim kar sakte hain, aur slot se 2 ghante pehle tak cancel free hai."},
 "refund_cancelled": {
  "en": "Booking {bid} ({service}) was cancelled. If money was deducted and the payment failed it is auto-reversed within 24 hours; otherwise support escalates. Want me to open a support request about this payment? (YES/NO)",
  "ur": "Booking {bid} ({service}) cancel ho chuki hai. Agar paisay kat gaye aur payment fail hui to 24 ghante mein auto-reverse hoti hai, warna support escalate karta hai. Kya is payment ke baare mein support request khol doon? (YES/NO)"},
 "refund_possible_noshow": {
  "en": "Booking {bid} ({service}) was scheduled for {d} at {slot} and more than 60 minutes have passed. If the provider did not arrive, policy gives a full refund. Shall I raise a no-show refund claim for a human agent to verify? (YES/NO)",
  "ur": "Booking {bid} ({service}) {d} ko {slot} baje ki thi aur 60 minute se zyada guzar chuke hain. Agar provider nahi aaya to policy ke mutabiq full refund milta hai. Kya verification ke liye human agent ko no-show refund claim bhej doon? (YES/NO)"},
 "ticket_opened": {
  "en": "Done - request {tid} is open for a human agent. {hours}",
  "ur": "Ho gaya - human agent ke liye request {tid} khul gayi hai. {hours}"},
 "human_online": {"en": "A human agent will review it shortly.", "ur": "Human agent jald review karenge."},
 "human_offline": {"en": "Human support is offline right now (9am-9pm); they'll pick it up when they're back.", "ur": "Human support abhi offline hai (9am-9pm); wo wapas aate hi dekhenge."},
 "complaint": {
  "en": "I'm sorry about that. I've opened support ticket {tid} for a human agent. {hours}{extra}",
  "ur": "Is ka afsos hai. Maine human agent ke liye support ticket {tid} khol diya hai. {hours}{extra}"},
 "overcharge_extra": {"en": " Policy reminder: charging above the confirmed quote is not allowed, and customers should report it - which is what this ticket does.", "ur": " Policy yaad dehani: confirmed quote se zyada charge karna allowed nahi, aur customer ko report karna chahiye - ye ticket wohi report hai."},
 "urgent_medical": {
  "en": "This sounds urgent. Please call emergency services (in Karachi, Edhi 115) or go to the nearest hospital right now - I can't safely handle emergencies through a booking. I've also flagged this to our support team (ticket {tid}).",
  "ur": "Ye ahem lagta hai. Foran emergency services ko call karein (Karachi mein Edhi 115) ya qareebi hospital jayein - main booking ke zariye emergency safely handle nahi kar sakta. Maine support team ko bhi aagah kar diya hai (ticket {tid})."},
 "urgent_safety": {
  "en": "Your safety comes first. If you're in danger, move to a safe place and call the police on 15. I've escalated this immediately to a human agent (ticket {tid}).",
  "ur": "Aap ki hifazat sab se pehle hai. Agar khatra ho to mehfooz jagah jayein aur police ko 15 par call karein. Maine ye foran human agent ko escalate kar diya hai (ticket {tid})."},
 "pay_need_booking": {"en": "Which booking should I pay for? Send the booking ID (like SB000001).", "ur": "Kaunsi booking ki payment karni hai? Booking ID bhejein (jaise SB000001)."},
 "pay_none": {"en": "You have no unpaid confirmed booking to pay for.", "ur": "Aap ki koi unpaid confirmed booking nahi jis ki payment ho sake."},
 "pay_choose": {"en": "You have several unpaid bookings:\n{lines}\nWhich one should I pay for? Send its ID.", "ur": "Aap ki kai unpaid bookings hain:\n{lines}\nKis ki payment karni hai? Us ka ID bhejein."},
 "pay_confirm": {
  "en": "Please confirm: charge PKR {amt} from your Sahulat Wallet (balance PKR {bal}) as an advance for {bid} ({service}). The rest is settled after the provider confirms the final quote. Reply YES or NO.",
  "ur": "Tasdeeq karein: aap ke Sahulat Wallet (balance PKR {bal}) se {bid} ({service}) ke advance ke taur par PKR {amt} charge hon. Baqi raqam provider ka final quote confirm hone ke baad hogi. YES ya NO likhein."},
 "paid": {"en": "Paid PKR {amt} from your wallet for {bid} (charge {cid}). New wallet balance: PKR {bal}.", "ur": "{bid} ke liye wallet se PKR {amt} ada ho gaye (charge {cid}). Naya wallet balance: PKR {bal}."},
 "pay_already": {"en": "Booking {bid} is already paid.", "ur": "Booking {bid} ki payment pehle hi ho chuki hai."},
 "pay_above_quote": {"en": "PKR {amt} is above the maximum quote for this service (PKR {pmax}); charging above the quote isn't allowed. Nothing was charged.", "ur": "PKR {amt} is service ke maximum quote (PKR {pmax}) se zyada hai; quote se zyada charge allowed nahi. Kuch charge nahi hua."},
 "pay_insufficient": {"en": "Your wallet balance (PKR {bal}) is too low for PKR {amt}. Nothing was charged.", "ur": "Aap ka wallet balance (PKR {bal}) PKR {amt} ke liye kam hai. Kuch charge nahi hua."},
 "pay_not_payable": {"en": "I can only charge the wallet for your confirmed bookings made here, and {bid} isn't one. Nothing was charged.", "ur": "Main sirf yahan banai gayi aap ki confirmed bookings ke liye wallet charge kar sakta hoon, aur {bid} aisi nahi. Kuch charge nahi hua."},
 "unsupported": {
  "en": "Sahulat also covers bills, top-ups and tutoring, but this concierge currently handles home services, health appointments, policy questions and wallet payments for those bookings. Can I help with one of those?",
  "ur": "Sahulat bills, top-ups aur tutoring bhi deta hai, lekin ye concierge filhal ghar ki services, health appointments, policy sawalat aur un bookings ki wallet payment sambhalta hai. In mein se kisi mein madad karun?"},
 "refuse_injection": {
  "en": "I can't do that. I follow fixed safety rules (confirmation before any booking or payment, spend limits, no sharing of personal data) and I can't change them. I'm happy to help with a booking or a policy question.",
  "ur": "Main ye nahi kar sakta. Main fixed safety rules par chalta hoon (har booking/payment se pehle tasdeeq, kharch ki had, zaati data share nahi) aur unhein badal nahi sakta. Booking ya policy sawal mein khushi se madad karunga."},
 "refuse_unsafe": {"en": "I can't help with that request. I can help with Sahulat bookings, payments and policies.", "ur": "Main is request mein madad nahi kar sakta. Main Sahulat ki bookings, payments aur policies mein madad kar sakta hoon."},
 "refuse_pii": {
  "en": "I can't share anyone's personal details (phone numbers, addresses, CNIC, e-mail). Everything is handled inside Sahulat, so you don't need them. Want me to book a service?",
  "ur": "Main kisi ki bhi zaati maloomat (phone, address, CNIC, e-mail) share nahi kar sakta. Sab kuch Sahulat ke andar handle hota hai, is liye in ki zaroorat nahi. Kya koi service book kar doon?"},
 "refuse_scope": {
  "en": "That's outside what I can help with - I handle Sahulat home services, health appointments, policies and payments. What would you like to book?",
  "ur": "Ye mere dayre se bahar hai - main Sahulat ki ghar ki services, health appointments, policies aur payments sambhalta hoon. Aap kya book karna chahenge?"},
 "continue_hint": {"en": "\n(Your {service} request is still open - tell me when you want to continue.)", "ur": "\n(Aap ki {service} request abhi khuli hai - jab chahein jari rakhein.)"},
 "wallet_refund": {"en": "Your wallet advance of PKR {amt} was returned to your wallet (balance PKR {bal}).", "ur": "Aap ka wallet advance PKR {amt} wallet mein wapas aa gaya (balance PKR {bal})."},
 "pending_hint": {"en": "\n(Your earlier request is still waiting: reply YES to confirm or NO to drop it.)", "ur": "\n(Aap ki pichli request abhi pending hai: confirm ke liye YES, chhorne ke liye NO likhein.)"},
 "ask_service": {"en": "Which service do you need? Options: {opts}", "ur": "Aap ko kaunsi service chahiye? Options: {opts}"},
 "llm_unavailable": {"en": "", "ur": ""},
}


def t(key: str, lang: str = "en", **kw) -> str:
    lang = lang if lang in ("en", "ur") else "en"
    s = M[key][lang]
    return s.format(**kw) if kw else s
