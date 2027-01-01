"""RGB 4 : garde de préchargement local, sans changement de cadence ni de qualité."""

# Marges conservatrices : laisser du temps au transfert et à la peinture.
PROFILES={"4":(0.70,0.55),"4.1":(0.85,0.75)}
FAST_REQUIRED=3


class AdaptivePrefetch:
    def __init__(self,profile="4"):
        self.stop_fraction,self.resume_fraction=PROFILES[profile]
        self.reset()

    def reset(self):
        self.suspended=False
        self.fast=0
        self.expected=None

    def scheduled(self,position):
        self.expected=position

    def observe(self,position,timing,fps_num,fps_den):
        """Décision pour l'image suivante après confirmation de la demande.

        timing : coût MLT+IPC réel, pas la latence HTTP. Une anticipation
        obsolète déclenche aussi l'arrêt, même après un décodage rapide.
        """
        obsolete=self.expected is not None and position!=self.expected
        self.expected=None
        period_us=1_000_000*fps_den/fps_num
        duration=sum(timing) if timing is not None else None
        before=self.suspended
        if obsolete or duration is None or duration>=period_us*self.stop_fraction:
            self.suspended=True
            self.fast=0
        elif self.suspended:
            if duration<=period_us*self.resume_fraction:
                self.fast+=1
                if self.fast>=FAST_REQUIRED:
                    self.suspended=False
                    self.fast=0
            else:
                self.fast=0
        return not self.suspended,obsolete,before and not self.suspended
