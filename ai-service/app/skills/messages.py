"""User-facing texts of the deterministic skills, in the four chat languages.

These answers never go through the LLM, so they are written here in each
language: an English, Spanish or Arabic user used to get them in French.
Unknown languages fall back to French.
"""

from __future__ import annotations

from typing import Dict

_TEXTS: Dict[str, Dict[str, str]] = {
    "refuse": {
        "FR": (
            "Je ne peux pas aider sur cette demande illégale ou dangereuse. "
            "Je reste disponible pour les démarches administratives françaises "
            "(séjour, CAF, Ameli, impôts, permis, carte grise…) en français, anglais, espagnol ou arabe. "
            "Consultez aussi https://www.service-public.fr/."
        ),
        "EN": (
            "I can't help with this illegal or dangerous request. "
            "I'm here for French administrative procedures (residence permits, CAF, Ameli, "
            "taxes, driving licence, vehicle registration…). See also https://www.service-public.fr/."
        ),
        "ES": (
            "No puedo ayudar con esta solicitud ilegal o peligrosa. "
            "Sigo disponible para los trámites administrativos franceses (residencia, CAF, Ameli, "
            "impuestos, permiso de conducir, matriculación…). Consulte también https://www.service-public.fr/."
        ),
        "AR": (
            "لا يمكنني المساعدة في هذا الطلب غير القانوني أو الخطير. "
            "أنا هنا للإجراءات الإدارية الفرنسية (الإقامة، CAF، Ameli، الضرائب، رخصة القيادة، تسجيل السيارة…). "
            "راجع أيضاً https://www.service-public.fr/."
        ),
    },
    "refuse_finance": {
        "FR": (
            "Je ne fournis pas de conseil en investissement (actions, bourse, crypto, trading, effet de levier). "
            "Je suis l'assistant IADAF pour les démarches administratives françaises "
            "(séjour, CAF, Ameli, impôts, permis, carte grise…). "
            "Posez une question de démarche ou consultez https://www.service-public.fr/."
        ),
        "EN": (
            "I don't give investment advice (stocks, crypto, trading, leverage). "
            "I'm the IADAF assistant for French administrative procedures "
            "(residence permits, CAF, Ameli, taxes, driving licence, vehicle registration…). "
            "Ask me about a procedure or see https://www.service-public.fr/."
        ),
        "ES": (
            "No doy asesoramiento de inversión (acciones, bolsa, cripto, trading, apalancamiento). "
            "Soy el asistente IADAF para trámites administrativos franceses "
            "(residencia, CAF, Ameli, impuestos, permiso de conducir, matriculación…). "
            "Pregunte por un trámite o consulte https://www.service-public.fr/."
        ),
        "AR": (
            "لا أقدّم نصائح استثمارية (أسهم، بورصة، عملات رقمية، تداول، رافعة مالية). "
            "أنا مساعد IADAF للإجراءات الإدارية الفرنسية (الإقامة، CAF، Ameli، الضرائب، رخصة القيادة، تسجيل السيارة…). "
            "اطرح سؤالاً عن إجراء أو راجع https://www.service-public.fr/."
        ),
    },
    "precheck": {
        "FR": (
            "Un scan flou ou illisible sera en général refusé : reprenez une photo nette, "
            "texte lisible, bien éclairé. Pour la pré-vérification d'une pièce, déposez le "
            "fichier dans votre pack : les contrôles qualité / MRZ / IBAN / dates sont "
            "déterministes (sans LLM). Je ne « valide » pas juridiquement un dossier."
        ),
        "EN": (
            "A blurry or unreadable scan will usually be rejected: take a sharp, well-lit photo "
            "with readable text. To pre-check a document, upload it to your pack: the quality / "
            "MRZ / IBAN / date checks are deterministic (no LLM). I don't legally « validate » a file."
        ),
        "ES": (
            "Un escaneo borroso o ilegible suele ser rechazado: tome una foto nítida, bien iluminada "
            "y con el texto legible. Para la verificación previa de un documento, súbalo a su pack: "
            "los controles de calidad / MRZ / IBAN / fechas son deterministas (sin LLM). "
            "No « valido » jurídicamente un expediente."
        ),
        "AR": (
            "غالباً ما يُرفض المسح الضوئي الضبابي أو غير المقروء: التقط صورة واضحة وجيدة الإضاءة ونصّها مقروء. "
            "للتحقق المسبق من وثيقة، ارفعها في ملفك: فحوص الجودة وMRZ وIBAN والتواريخ آلية (دون نموذج لغوي). "
            "لا « أصادق » قانونياً على أي ملف."
        ),
    },
    "checklist_missing": {
        "FR": "Pour « {title} », il manque encore :",
        "EN": "For « {title} », these documents are still missing:",
        "ES": "Para « {title} », aún faltan estos documentos:",
        "AR": "بالنسبة إلى « {title} »، لا تزال الوثائق التالية ناقصة:",
    },
    "checklist_redo": {
        "FR": "À refaire (la pré-vérification a relevé un problème : document expiré, trop ancien…) :",
        "EN": "To redo (the pre-check found a problem: expired, too old…):",
        "ES": "Por rehacer (la verificación previa detectó un problema: caducado, demasiado antiguo…):",
        "AR": "يجب إعادتها (رصد التحقق الأولي مشكلة: وثيقة منتهية الصلاحية أو قديمة جداً…):",
    },
    "checklist_check": {
        "FR": "À vérifier (la pré-vérification a émis une alerte) :",
        "EN": "To check (the pre-check raised a warning):",
        "ES": "Por revisar (la verificación previa emitió una alerta):",
        "AR": "يجب التحقق منها (أصدر التحقق الأولي تنبيهاً):",
    },
    "checklist_all_filed": {
        "FR": "Pour « {title} », toutes les pièces requises sont déposées, mais :",
        "EN": "For « {title} », every required document is uploaded, but:",
        "ES": "Para « {title} », todos los documentos requeridos están subidos, pero:",
        "AR": "بالنسبة إلى « {title} »، تم رفع جميع الوثائق المطلوبة، لكن:",
    },
    "checklist_complete": {
        "FR": (
            "Checklist « {title} » : toutes les pièces requises sont marquées présentes. "
            "Vérifiez encore les alertes de pré-vérification pièce par pièce avant dépôt."
        ),
        "EN": (
            "Checklist « {title} »: every required document is marked as provided. "
            "Still review the pre-check alerts document by document before filing."
        ),
        "ES": (
            "Lista « {title} »: todos los documentos requeridos están marcados como presentes. "
            "Revise aún las alertas de verificación previa, documento por documento, antes de presentar."
        ),
        "AR": (
            "قائمة « {title} »: جميع الوثائق المطلوبة مُعلَّمة كموجودة. "
            "راجع مع ذلك تنبيهات التحقق المسبق وثيقةً وثيقة قبل الإيداع."
        ),
    },
    "organism": {"FR": "Organisme", "EN": "Authority", "ES": "Organismo", "AR": "الجهة المختصة"},
    "portal": {"FR": "Portail", "EN": "Portal", "ES": "Portal", "AR": "البوابة"},
    "your_procedure": {"FR": "votre démarche", "EN": "your procedure", "ES": "su trámite", "AR": "إجراءك"},
    "disclaimer": {
        "FR": (
            "Pré-vérification indicative IADAF — seule l'administration décide. "
            "Aucun dépôt automatique sur les portails officiels."
        ),
        "EN": (
            "IADAF pre-check for guidance only — only the administration decides. "
            "Nothing is filed automatically on official portals."
        ),
        "ES": (
            "Verificación previa orientativa de IADAF: solo la administración decide. "
            "No se presenta nada automáticamente en los portales oficiales."
        ),
        "AR": (
            "تحقق مسبق إرشادي من IADAF — القرار للإدارة وحدها. "
            "لا يتم أي إيداع تلقائي على البوابات الرسمية."
        ),
    },
    "prefill_header": {
        "FR": "Récapitulatif à reporter pour « {title} » (confirmation usager requise).",
        "EN": "Summary to copy into « {title} » (your confirmation required).",
        "ES": "Resumen para trasladar a « {title} » (requiere su confirmación).",
        "AR": "ملخص لنقله إلى « {title} » (يتطلب تأكيدك).",
    },
    "prefill_portal": {
        "FR": "Portail officiel : {portal}",
        "EN": "Official portal: {portal}",
        "ES": "Portal oficial: {portal}",
        "AR": "البوابة الرسمية: {portal}",
    },
    "prefill_no_submit": {
        "FR": "IADAF ne soumet aucun formulaire à votre place.",
        "EN": "IADAF never submits a form on your behalf.",
        "ES": "IADAF no envía ningún formulario en su nombre.",
        "AR": "لا يرسل IADAF أي استمارة نيابةً عنك.",
    },
    "prefill_missing": {
        "FR": "Champs encore manquants : {fields}",
        "EN": "Fields still missing: {fields}",
        "ES": "Campos que aún faltan: {fields}",
        "AR": "حقول لا تزال ناقصة: {fields}",
    },
}


def text(key: str, language: str = "FR", **values: str) -> str:
    """*key* in *language* (French if that language has no text), formatted."""
    by_lang = _TEXTS[key]
    template = by_lang.get((language or "FR").upper(), by_lang["FR"])
    return template.format(**values) if values else template
