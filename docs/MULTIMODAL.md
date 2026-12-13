# Multimodal image report extraction

The protected research workspace supports readable PNG/JPEG accident report images (up to 5 MiB) with optional researcher text context. The FastAPI route `POST /extraction/image` accepts JSON with `image_base64`, `mime_type` (`image/png` or `image/jpeg`), optional `article_context`, and `confirmed: true`. Use the private `X-API-Key` header. The route validates the encoded payload and file signature, sends image bytes and instructions to the configured Gemini model, and returns the existing ExtractionResponse schema. Images are not stored by the application; they are sent to the external provider, so do not upload confidential or unauthorized material. File signature checks are not a comprehensive image integrity check.

## Worked example

1. Sign in to the research workspace and open AI Extraction. Clear any existing draft and return active queued articles before changing input mode.
2. Select Image report. Enter source `Synthetic multimodal test`, language English or Bengali, URL `https://example.com/accidentlens-image-en` or `https://example.com/accidentlens-image-bn`, and leave publication date blank (not given separately in the example).
3. Upload [English fixture](examples/synthetic-image-report-en.png) or [Bengali fixture](examples/synthetic-image-report-bn.png). Review the image, confirm authorization and click Extract accident information. No extra context is needed.
4. Compare the resulting fields to the visible report: date 2026-12-01, time approximately 09:30, district Cumilla, category Level Crossing, type Collision, passenger train and car, injuries 2 (reported), fatalities unknown, and cause unknown. These are expected fields, not a recorded model result. Review all fields before optional registration. Do not mix synthetic fixtures with real research data.
5. The existing human review, registration, linkage and HFACS workflow follows. The uploaded image is not persisted; retain the original authorized image separately for audit.

## Limits

Public demo users cannot invoke image extraction. Image recognition is not verified for handwriting, accident scene photographs, degraded scans, multiple events, or tables. The application does not independently validate provider accuracy. Only the original report and human review can establish whether the output is supported. Uploads may be lost when navigating or disconnecting. Actual local/cloud verification must be recorded separately; the fixture expectations are not validation results.
