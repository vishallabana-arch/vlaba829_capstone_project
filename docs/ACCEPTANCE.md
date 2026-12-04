AC-1: GIVEN valid dates & occupancy WHEN search_rooms() THEN only rooms available for the full 
range are returned. 
AC-2: GIVEN pricing_rules WHEN price_stay() THEN season × occupancy surge × LOS discount × tier 
discount are applied in order. 
AC-3: GIVEN an available item WHEN hold() THEN status = PENDING with expires_at = now + 15 min. 
AC-4: GIVEN a held item WHEN a second booking targets it THEN it is rejected (no double-booking). 
AC-5: GIVEN a PENDING hold > 15 min unpaid WHEN the scheduler runs THEN status = CANCELLED & 
inventory released. 
AC-6: GIVEN a CONFIRMED booking WHEN cancel() THEN status = CANCELLED, inventory released, refund 
requested (idempotent). 