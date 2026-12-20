# SENTRY · Inspección 3D antes de cubrir
Proposed implementation cut for Astra 6.3. No live LingBot reconstruction
or field measurement is claimed. Start with one authorized open slab zone
or corridor and one installation discipline.

1. **Identify the work.** Open the zone from QR; resolve the approved
   drawing revision and coordinate frame on the server. The same QR can reopen
   that zone after covering, with approved routes and dated last-visible evidence
   separately labeled. It is not a live view through concrete. For the first scene,
   select an opening/sleeve, a visible pipe and a conduit from the plan.
2. **Capture while it is visible.** Keep a continuous, authorized set of
   overlapping phone views of the route, openings and fixed references.
   Record the site, zone, time, approved revision and capture source. Retain
   originals privately; do not upload them to GitHub or Vercel.
3. **Run reconstruction on a separate NVIDIA worker.** The
   [LingBot-Map upstream docs](https://github.com/robbyant/lingbot-map#readme)
   give CUDA and model setup notes. Pin an upstream revision and verify both
   dependency and weight licenses, GPU/VRAM, driver and supported PyTorch before
   installing. Start with a short, authorized fixture. The separate reconstruction prototype has a mock-runner contract only. Do not confuse a running
   process with a verified reconstruction.
4. **View three clearly labeled layers.** Approved design in a translucent
   reference color; observed reconstruction; review markers for missing,
   displaced or uncertain features. Use top view/cross-section and select a
   pipe or opening to get its plan revision and evidence date. Unknown and
   covered areas stay **not observed**, never reconstructed from visual guesses.
5. **Validate scale before showing any measurements.** Use independent known
   dimensions and control points. Report coverage, residual and uncertainty;
   refuse numerical output if registration or scale is insufficient. For
   accepted data compare with site-approved tolerances, then route a suspected
   mismatch to a human reviewer. No automatic authorization to close or pour.
6. **Ship web-friendly output.** Use capped points/mesh detail, separate
   mobile rendering from worker inference, controls initially top-down and
   orbit, and test native iPhone/Android browser frame times. Dark Dream and
   accessible review controls apply here too.

**Acceptance tests:** correct route, shifted sleeve, missing visible conduit,
two routes overlapping in the plan, incomplete visibility, changed plan revision,
and uncertain registration. Evaluate compared dimensions against independent
tape/laser control. Generated textures affect only visual presentation.
Drone imagery can be imported later from authorized captures; no flight control.
