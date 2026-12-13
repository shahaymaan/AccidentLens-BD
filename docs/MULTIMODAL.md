# Multimodal image report extraction

The protected research workspace supports readable PNG/JPEG accident report images (up to 5 MiB) with optional researcher text context. The FastAPI route `POST /extraction/image` accepts JSON with `image_base64`, `mime_type` (`image/png` or `image/jpeg`), optional `article_context`, and `confirmed: true`. Use the private `X-API-Key` header. The route validates the encoded payload and file signature, sends image bytes and instructions to the configured Gemini model, and returns the existing ExtractionResponse schema. Images are not stored by the application; they are sent to the external provider, so do not upload confidential or unauthorized material. File signature checks are not a comprehensive image integrity check.

## Worked example

1. Sign in to the research workspace and open AI Extraction. Clear any existing draft and return active queued articles before changing input mode.
2. Select Image report. Enter source `Synthetic multimodal test`, language English or Bengali, URL `https://example.com/accidentlens-image-en` or `https://example.com/accidentlens-image-bn`, and leave publication date blank (not given separately in the example).
3. Upload [English fixture](examples/synthetic-image-report-en.png) or [Bengali fixture](examples/synthetic-image-report-bn.png). Review the image, confirm authorization and click Extract accident information. No extra context is needed.
4. Compare the resulting fields to the visible report: date 2026-12-01, time approximately 09:30, district Cumilla, category Level Crossing, type Collision, passenger train and car, injuries 2 (reported), fatalities unknown, and cause unknown. These are expected fields, not a recorded model result. Review all fields before optional registration. Do not mix synthetic fixtures with real research data.
5. The existing human review, registration, linkage and HFACS workflow follows. The uploaded image is not persisted; retain the original authorized image separately for audit.

## Limits

Public demo users can inspect the two recorded image examples and practice correcting the fatality interpretation, but cannot invoke fresh image extraction. Choose **Launch public demo → Multimodal extraction example → Bengali or English**, then **Unknown (not reported)** in the human-verification exercise. The selected observations are not new Gemini outputs. Local Bengali rendering was verified at the public image-demo extension; see [the illustrated walkthrough](WORKFLOW.md#a2-public-multimodal-image-example--no-access-key). Image recognition is not verified for handwriting, accident scene photographs, degraded scans, multiple events, or tables. The application does not independently validate provider accuracy. Only the original report and human review can establish whether the output is supported. Uploads may be lost when navigating or disconnecting. The fixture expectations are distinct from actual review results.


## Observed verification — December 13, 2026

| Check | Observation |
|---|---|
| Local Bengali fixture | Gemini extraction reached review and source report/mention registration succeeded. Date, time, district, category, vehicle types and two injuries were consistent with the fixture; fatalities remained null in the displayed JSON. |
| Local API smoke tests | Protected image route rejects unauthorized and invalid-image requests without provider calls. |
| Cloud English fixture | Gemini extraction reached human review with the expected category, district, vehicles and two injuries. The displayed fatality count was 0 with reported qualifier, but the fixture says fatalities were not reported. Correct both to unknown before registration. The screenshot does not identify the precise origin of the error. Registration of this English example was not demonstrated. |
| Cloud API | Healthy; `/extraction/image` listed alongside text extraction, discovery and public demo endpoints. |

![Actual Bengali local registration](screenshots/image-bn-registration.webp)

![Actual English cloud review with missing-fatality interpretation requiring correction](screenshots/image-en-cloud-review.webp)

Two controlled examples establish that the feature functions, not its population-level extraction accuracy. No automated inference of causation is supported.
