import torch
import torch.nn as nn


class LBOForecasterNet(nn.Module):
    def __init__(
        self,
        num_features: int = 9,
        hidden_dim: int = 64,
        forecast_years: int = 2
    ):
        super().__init__()
        self.forecast_years = forecast_years

        self.lstm = nn.LSTM(
            num_features,
            hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )

        self.ops_head = nn.Sequential(
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Linear(64, forecast_years * 4)
        )

        self.multiple_head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Softplus()
        )

    def forward(self, x_hist, entry_ebitda):

        x_norm = x_hist / (
            entry_ebitda.view(-1, 1, 1) + 1e-5
        )

        lstm_out, _ = self.lstm(x_norm)
        context_vec = lstm_out[:, -1, :]

        ops_ratios = self.ops_head(context_vec).view(
            -1, self.forecast_years, 4
        )

        ebitda_fc = torch.clamp(
            ops_ratios[:, :, 0] + 1.0, min=0.1
        ) * entry_ebitda.unsqueeze(1)

        capex_fc = torch.clamp(
            ops_ratios[:, :, 1], min=0.01
        ) * entry_ebitda.unsqueeze(1)

        nwc_fc = (
            ops_ratios[:, :, 2] * entry_ebitda.unsqueeze(1)
        )

        da_fc = torch.clamp(
            ops_ratios[:, :, 3], min=0.01
        ) * entry_ebitda.unsqueeze(1)

        exit_mult = (
            self.multiple_head(context_vec).squeeze(-1) + 3.0
        )

        return ebitda_fc, capex_fc, nwc_fc, da_fc, exit_mult

